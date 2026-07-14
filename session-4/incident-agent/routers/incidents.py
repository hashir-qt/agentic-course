# GET /incidents and GET /incidents/{id} — read the JSON file the agent writes to.

from fastapi import APIRouter, HTTPException
import incident_store

router = APIRouter(tags=["Incidents"])


@router.get("/incidents")
async def list_incidents():
    return incident_store.list_incidents()


@router.get("/incidents/{incident_id}")
async def get_incident(incident_id: int):
    incident = incident_store.get_incident(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail=f"No incident {incident_id}")
    return incident
