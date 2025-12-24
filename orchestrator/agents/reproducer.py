import os
import requests
import time
from typing import Dict, Any
from sqlalchemy.orm import Session
from apps.api.database import SessionLocal
from apps.api.models import Finding
from ..tools.tracing import ToolSpan

def reproducer_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    with ToolSpan("reproducer_agent", service=state.get("service")):
        db: Session = SessionLocal()
        try:
            incident_id = state["incident_id"]
            service = state["service"]
            
            staging_url = os.getenv("STAGING_URL", "http://localhost:3000")
            test_endpoint = f"{staging_url}/api/health"
            
            # Run smoke test
            start_time = time.time()
            success = False
            error_msg = None
            status_code = None
            
            try:
                response = requests.get(test_endpoint, timeout=10)
                status_code = response.status_code
                success = response.status_code == 200
                latency_ms = round((time.time() - start_time) * 1000, 2)
            except Exception as e:
                error_msg = str(e)
                latency_ms = round((time.time() - start_time) * 1000, 2)
            
            # Create reproducer finding
            finding = Finding(
                incident_id=incident_id,
                type="reproducer",
                payload={
                    "service": service,
                    "test_url": test_endpoint,
                    "success": success,
                    "status_code": status_code,
                    "latency_ms": latency_ms,
                    "error_msg": error_msg,
                    "timestamp": time.time()
                },
                score=1.0 if success else 0.0
            )
            db.add(finding)
            db.commit()
            
            # Update state
            new_state = state.copy()
            new_state.update({
                "reproducer_result": {
                    "success": success,
                    "latency_ms": latency_ms,
                    "status_code": status_code
                },
                "findings": state.get("findings", []) + [{
                    "type": "reproducer",
                    "data": {
                        "success": success,
                        "latency_ms": latency_ms,
                        "error_msg": error_msg
                    }
                }]
            })
            
            return new_state
            
        finally:
            db.close()