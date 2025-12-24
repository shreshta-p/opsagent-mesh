from typing import Dict, Any
from sqlalchemy.orm import Session
from apps.api.database import SessionLocal
from apps.api.models import Finding, Incident
from ..tools.slack import post_summary
from ..tools.tracing import ToolSpan

def comms_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    with ToolSpan("comms_agent", incident_id=state.get("incident_id")):
        db: Session = SessionLocal()
        try:
            incident_id = state["incident_id"]
            
            # Get incident details for Slack message
            incident = db.query(Incident).filter(Incident.id == incident_id).first()
            if not incident:
                raise ValueError(f"Incident {incident_id} not found")
            
            # Prepare payload for Slack
            payload = {
                "service": state["service"],
                "severity": state["severity"],
                "status": state["status"],
                "symptom": incident.symptom,
                "hypotheses": state.get("hypotheses", [])
            }
            
            # Post to Slack
            slack_ts = post_summary(incident_id, payload)
            
            # Create comms finding
            finding = Finding(
                incident_id=incident_id,
                type="comms",
                payload={
                    "slack_ts": slack_ts,
                    "platform": "slack",
                    "summary_sent": True,
                    "hypothesis_count": len(state.get("hypotheses", []))
                },
                score=1.0
            )
            db.add(finding)
            
            # Update incident status
            incident.status = "communicated"
            db.commit()
            
            # Update state
            new_state = state.copy()
            new_state.update({
                "status": "communicated",
                "slack_ts": slack_ts,
                "findings": state.get("findings", []) + [{
                    "type": "comms", 
                    "data": {
                        "slack_ts": slack_ts,
                        "platform": "slack",
                        "summary_sent": True
                    }
                }]
            })
            
            return new_state
            
        finally:
            db.close()