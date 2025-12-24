import os
import json
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from apps.api.database import SessionLocal
from apps.api.models import Finding
from ..tools.tracing import ToolSpan

def topologist_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    with ToolSpan("topologist_agent", service=state.get("service")):
        db: Session = SessionLocal()
        try:
            incident_id = state["incident_id"]
            service = state["service"]
            
            # Load topology
            topology_file = os.path.join(os.path.dirname(__file__), "../../data/synthetic/topology.json")
            
            try:
                with open(topology_file, 'r') as f:
                    topology = json.load(f)
            except FileNotFoundError:
                # Default topology if file doesn't exist
                topology = {
                    "nodes": [
                        {"id": "checkout"},
                        {"id": "payments"},
                        {"id": "inventory"},
                        {"id": "users"}
                    ],
                    "edges": [
                        ["checkout", "payments"],
                        ["checkout", "inventory"],
                        ["checkout", "users"]
                    ]
                }
            
            # Find impacted services (service + immediate neighbors)
            impacted = {service}
            
            for edge in topology.get("edges", []):
                if edge[0] == service:
                    impacted.add(edge[1])
                elif edge[1] == service:
                    impacted.add(edge[0])
            
            impacted_list = list(impacted)
            
            # Create topology finding
            finding = Finding(
                incident_id=incident_id,
                type="topology",
                payload={
                    "impacted": impacted_list,
                    "primary_service": service,
                    "neighbor_count": len(impacted_list) - 1
                },
                score=len(impacted_list) / 10.0  # Simple scoring based on blast radius
            )
            db.add(finding)
            db.commit()
            
            # Update state
            new_state = state.copy()
            new_state.update({
                "impacted_services": impacted_list,
                "findings": state.get("findings", []) + [{
                    "type": "topology",
                    "data": {
                        "impacted": impacted_list,
                        "primary_service": service,
                        "neighbor_count": len(impacted_list) - 1
                    }
                }]
            })
            
            return new_state
            
        finally:
            db.close()