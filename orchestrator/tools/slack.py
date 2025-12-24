import os
import requests
from typing import Dict, Any
from .tracing import ToolSpan

def post_summary(incident_id: str, payload: Dict[str, Any]) -> str:
    with ToolSpan("post_slack", incident_id=incident_id):
        webhook_url = os.getenv("SLACK_WEBHOOK_URL")
        
        if not webhook_url:
            print(f"No Slack webhook configured, would post: {payload}")
            return "mock_message_ts_123"
        
        # Format Slack message
        service = payload.get('service', 'unknown')
        severity = payload.get('severity', 'unknown')
        hypotheses = payload.get('hypotheses', [])
        
        text = f"🚨 *Incident {incident_id[:8]}* — {service} — {severity.upper()}"
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"Incident {incident_id[:8]} — {service}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Severity:* {severity.upper()}"
                    },
                    {
                        "type": "mrkdwn", 
                        "text": f"*Status:* {payload.get('status', 'investigating')}"
                    }
                ]
            }
        ]
        
        if payload.get('symptom'):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Symptom:* {payload['symptom']}"
                }
            })
        
        if hypotheses:
            hypothesis_text = "\n".join([
                f"• {h.get('cause', 'Unknown')} (confidence: {h.get('confidence', 0):.0%})"
                for h in hypotheses[:3]
            ])
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Top Hypotheses:*\n{hypothesis_text}"
                }
            })
        
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"<http://localhost:3000/incidents/{incident_id}|View Details>"
            }
        })
        
        slack_payload = {
            "text": text,
            "blocks": blocks
        }
        
        response = requests.post(
            webhook_url,
            json=slack_payload,
            timeout=10
        )
        response.raise_for_status()
        
        return "sent_" + incident_id[:8]