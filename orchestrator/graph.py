from typing import Dict, Any
from .agents.sentinel import sentinel_agent
from .agents.topologist import topologist_agent
from .agents.hypothesis import hypothesis_agent
from .agents.comms import comms_agent
from .tools.tracing import ToolSpan, init_tracing

# Initialize tracing
init_tracing()

async def run_incident_analysis(incident_id: str):
    """Run the complete incident analysis workflow"""
    with ToolSpan("incident_analysis", incident_id=incident_id):
        # Initial state
        state = {
            "incident_id": incident_id,
            "service": "",  # Will be populated by sentinel
            "severity": "",  # Will be populated by sentinel
            "status": "investigating",
            "findings": [],
            "impacted_services": [],
            "hypotheses": [],
            "slack_ts": ""
        }
        
        try:
            # Run agents in sequence: Sentinel → Topologist → Hypothesis → Comms
            print(f"Running Sentinel for incident {incident_id}")
            state = sentinel_agent(state)
            
            print(f"Running Topologist for incident {incident_id}")
            state = topologist_agent(state)
            
            print(f"Running Hypothesis for incident {incident_id}")
            state = hypothesis_agent(state)
            
            print(f"Running Comms for incident {incident_id}")
            state = comms_agent(state)
            
            print(f"Analysis complete for incident {incident_id}")
            return state
            
        except Exception as e:
            print(f"Error in analysis pipeline for incident {incident_id}: {e}")
            raise