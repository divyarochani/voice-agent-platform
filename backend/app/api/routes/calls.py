from fastapi import APIRouter, Depends
from app.core.auth import get_current_user
from app.core.database import get_db
from datetime import datetime

router = APIRouter(prefix="/api/calls", tags=["calls"])

@router.get("/{agent_id}")
async def get_calls(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db),
                    page: int = 1, limit: int = 20):
    # Development mode - return mock data
    if db is None:
        mock_calls = [
            {
                "_id": "dev_call_1",
                "agent_id": agent_id,
                "user_id": current_user["_id"],
                "lead_name": "John Doe",
                "phone": "+919876543210",
                "status": "completed",
                "outcome": "interested",
                "duration": "2:30",
                "sentiment": "positive",
                "created_at": datetime.utcnow()
            },
            {
                "_id": "dev_call_2",
                "agent_id": agent_id, 
                "user_id": current_user["_id"],
                "lead_name": "Jane Smith",
                "phone": "+919876543211",
                "status": "completed",
                "outcome": "callback",
                "duration": "1:45",
                "sentiment": "neutral",
                "created_at": datetime.utcnow()
            }
        ]
        return {"calls": mock_calls}
    
    # Get the agent to find the correct agent_id string
    from bson import ObjectId
    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        return {"calls": []}
    
    # Use the agent_id string for call log queries
    agent_string_id = agent.get("agent_id", "")
    
    skip = (page-1)*limit
    logs = await db.call_logs.find({"agent_id": agent_string_id, "user_id": current_user["_id"]})\
                             .sort("created_at", -1).skip(skip).limit(limit).to_list(length=limit)
    for l in logs:
        l["_id"] = str(l["_id"])
    return {"calls": logs}

@router.get("/{agent_id}/live")
async def get_live_call_status(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Get current live call status and queue for the agent."""
    if db is None:
        return {
            "current_call": None,
            "queue": [],
            "stats": {"total": 0, "completed": 0, "queued": 0}
        }
    
    # Get the agent to find the correct agent_id string
    from bson import ObjectId
    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        return {
            "current_call": None,
            "queue": [],
            "stats": {"total": 0, "completed": 0, "queued": 0}
        }
    
    # Use the agent_id string for lead queries
    agent_string_id = agent.get("agent_id", "")
    
    # Get current calling lead
    current_call = await db.leads.find_one({"agent_id": agent_string_id, "status": "calling"})
    if current_call:
        current_call["_id"] = str(current_call["_id"])
    
    # Get queued leads
    queue = await db.leads.find({"agent_id": agent_string_id, "status": "queued"}).limit(5).to_list(length=5)
    for lead in queue:
        lead["_id"] = str(lead["_id"])
    
    # Get stats
    total = await db.leads.count_documents({"agent_id": agent_string_id})
    completed = await db.leads.count_documents({"agent_id": agent_string_id, "status": "done"})
    queued = await db.leads.count_documents({"agent_id": agent_string_id, "status": "queued"})
    
    return {
        "current_call": current_call,
        "queue": queue,
        "stats": {"total": total, "completed": completed, "queued": queued}
    }
