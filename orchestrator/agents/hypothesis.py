from typing import Dict, Any, List
from sqlalchemy.orm import Session
from apps.api.database import SessionLocal
from apps.api.models import Finding
from ..tools.model import model
from ..tools.logs import read_logs
from ..tools.metrics import read_metrics
from ..tools.tracing import ToolSpan

def hypothesis_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    with ToolSpan("hypothesis_agent", incident_id=state.get("incident_id")):
        db: Session = SessionLocal()
        try:
            incident_id = state["incident_id"]
            impacted_services = state.get("impacted_services", [state["service"]])
            
            # Gather data
            logs = read_logs(impacted_services, window_minutes=15)
            metrics = read_metrics(window="30m")
            
            # Prepare context for LLM
            system_prompt = """You are an SRE assistant analyzing a production incident. 
Using provided logs and metrics, return up to 3 plausible root causes with evidence and confidence (0-1). 
Focus on common issues like database problems, deployment issues, resource exhaustion, or external dependencies.
Respond ONLY as JSON with schema:
{"hypotheses":[{"cause":str,"evidence":str,"confidence":float}]}"""
            
            inputs = {
                "service": state["service"],
                "severity": state["severity"],
                "symptom": state.get("symptom", "Performance degradation"),
                "impacted_services": impacted_services,
                "recent_logs": logs[:50],  # Limit to recent 50 logs
                "metrics": metrics,
                "findings": state.get("findings", [])
            }
            
            # Call LLM
            response = model.call_json(system_prompt, inputs)
            hypotheses = response.get("hypotheses", [])
            
            # Calculate overall confidence score
            max_confidence = max((h.get("confidence", 0) for h in hypotheses), default=0)
            
            # Create hypothesis finding
            finding = Finding(
                incident_id=incident_id,
                type="hypothesis",
                payload=response,
                score=max_confidence
            )
            db.add(finding)
            
            # Update incident status
            from apps.api.models import Incident
            incident = db.query(Incident).filter(Incident.id == incident_id).first()
            if incident:
                incident.status = "analysis-complete"
                
            db.commit()
            
            # Update state
            new_state = state.copy()
            new_state.update({
                "status": "analysis-complete", 
                "hypotheses": hypotheses,
                "findings": state.get("findings", []) + [{
                    "type": "hypothesis",
                    "data": response,
                    "score": max_confidence
                }]
            })
            
            return new_state
            
        finally:
            db.close()