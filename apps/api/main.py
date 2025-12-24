import os
import asyncio
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Dict, Any

from .database import get_db, init_db
from .models import Incident, Finding
from .schemas import AlertRequest, AlertResponse, IncidentResponse, HealthResponse
from orchestrator.graph import run_incident_analysis

app = FastAPI(title="OpsAgent Mesh API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow()
    )

@app.post("/ingest/alert", response_model=AlertResponse)
async def ingest_alert(alert: AlertRequest, db: Session = Depends(get_db)):
    # Check for existing incident with same fingerprint in last 10 minutes
    recent_cutoff = datetime.utcnow() - timedelta(minutes=10)
    existing = db.query(Incident).filter(
        Incident.fingerprint == alert.fingerprint,
        Incident.created_at >= recent_cutoff
    ).first()
    
    if existing:
        incident_id = str(existing.id)
        # Add dedup finding
        finding = Finding(
            incident_id=existing.id,
            type="sentinel",
            payload={"dedup": True, "original_alert_id": alert.id},
            score=1.0
        )
        db.add(finding)
        db.commit()
    else:
        # Create new incident
        incident = Incident(
            status="investigating",
            severity=alert.severity,
            service=alert.service,
            fingerprint=alert.fingerprint,
            symptom=alert.symptom,
            summary_json={"alert_id": alert.id}
        )
        db.add(incident)
        db.commit()
        db.refresh(incident)
        incident_id = str(incident.id)
    
    # Trigger async analysis
    asyncio.create_task(run_analysis(incident_id))
    
    return AlertResponse(incident_id=incident_id)

@app.get("/incidents", response_model=list[IncidentResponse])
async def list_incidents(db: Session = Depends(get_db)):
    incidents = db.query(Incident).order_by(Incident.created_at.desc()).limit(50).all()
    result = []
    for incident in incidents:
        findings = db.query(Finding).filter(Finding.incident_id == incident.id).all()
        result.append(IncidentResponse(
            id=str(incident.id),
            created_at=incident.created_at,
            updated_at=incident.updated_at,
            status=incident.status,
            severity=incident.severity,
            service=incident.service,
            fingerprint=incident.fingerprint,
            summary_json=incident.summary_json,
            symptom=incident.symptom,
            findings=[{
                "id": str(f.id),
                "type": f.type,
                "payload": f.payload,
                "score": f.score,
                "created_at": f.created_at
            } for f in findings]
        ))
    return result

@app.get("/incidents/{incident_id}", response_model=IncidentResponse)
async def get_incident(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    findings = db.query(Finding).filter(Finding.incident_id == incident.id).all()
    
    return IncidentResponse(
        id=str(incident.id),
        created_at=incident.created_at,
        updated_at=incident.updated_at,
        status=incident.status,
        severity=incident.severity,
        service=incident.service,
        fingerprint=incident.fingerprint,
        summary_json=incident.summary_json,
        symptom=incident.symptom,
        findings=[{
            "id": str(f.id),
            "type": f.type,
            "payload": f.payload,
            "score": f.score,
            "created_at": f.created_at
        } for f in findings]
    )

async def run_analysis(incident_id: str):
    try:
        await run_incident_analysis(incident_id)
    except Exception as e:
        print(f"Analysis failed for incident {incident_id}: {e}")