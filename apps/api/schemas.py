from pydantic import BaseModel
from datetime import datetime
from typing import Dict, List, Any, Optional
import uuid

class AlertRequest(BaseModel):
    id: str
    service: str
    severity: str
    ts: datetime
    symptom: str
    fingerprint: str

class AlertResponse(BaseModel):
    incident_id: str

class FindingResponse(BaseModel):
    id: str
    type: str
    payload: Dict[str, Any]
    score: Optional[float]
    created_at: datetime

class IncidentResponse(BaseModel):
    id: str
    created_at: datetime
    updated_at: datetime
    status: str
    severity: str
    service: str
    fingerprint: Optional[str]
    summary_json: Optional[Dict[str, Any]]
    symptom: Optional[str]
    findings: List[FindingResponse]

class HealthResponse(BaseModel):
    status: str
    timestamp: datetime