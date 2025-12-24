import os
from datetime import datetime, timedelta
from typing import Dict, Any
from sqlalchemy.orm import Session
from apps.api.database import SessionLocal
from apps.api.models import Incident, Finding
from ..tools.tracing import ToolSpan

def sentinel_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    with ToolSpan("sentinel_agent", incident_id=state.get("incident_id")):
        db: Session = SessionLocal()
        try:
            incident_id = state["incident_id"]
            
            # Get incident details
            incident = db.query(Incident).filter(Incident.id == incident_id).first()
            if not incident:
                raise ValueError(f"Incident {incident_id} not found")
            
            # Check if this was a dedup case
            recent_cutoff = datetime.utcnow() - timedelta(minutes=10)
            duplicate_count = db.query(Incident).filter(
                Incident.fingerprint == incident.fingerprint,
                Incident.created_at >= recent_cutoff
            ).count()
            
            is_dedup = duplicate_count > 1
            
            # Create sentinel finding
            finding = Finding(
                incident_id=incident.id,
                type="sentinel",
                payload={
                    "dedup": is_dedup,
                    "fingerprint": incident.fingerprint,
                    "blast_radius": [incident.service],
                    "duplicate_count": duplicate_count
                },
                score=1.0
            )
            db.add(finding)
            
            # Update incident status
            incident.status = "triage"
            db.commit()
            
            # Update state
            new_state = state.copy()
            new_state.update({
                "status": "triage",
                "service": incident.service,
                "severity": incident.severity,
                "findings": state.get("findings", []) + [{
                    "type": "sentinel",
                    "data": {
                        "dedup": is_dedup,
                        "blast_radius": [incident.service],
                        "duplicate_count": duplicate_count
                    }
                }]
            })
            
            return new_state
            
        finally:
            db.close()