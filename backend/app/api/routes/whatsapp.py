"""
WhatsApp API routes — Azure Communication Services only. No Twilio.
"""
from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user
from app.core.database import get_db
from app.services.enhanced_whatsapp_service import enhanced_whatsapp_service
from bson import ObjectId

router = APIRouter(prefix="/api/whatsapp", tags=["whatsapp"])


@router.post("/send-follow-up/{agent_id}")
async def send_follow_up(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Send Azure WhatsApp follow-up messages to leads who didn't answer."""
    if db is None:
        return {"sent": 0, "failed": 0, "message": "Development mode — no database"}

    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        raise HTTPException(404, "Agent not found")

    result = await enhanced_whatsapp_service.send_follow_up_messages(
        agent_id=agent.get("agent_id", ""),
        user_id=current_user["_id"],
        db=db,
    )
    return result


@router.get("/status/{agent_id}")
async def get_whatsapp_status(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """WhatsApp sending statistics for an agent."""
    if db is None:
        return {"total_no_answer": 0, "whatsapp_sent": 0, "whatsapp_failed": 0, "pending": 0}

    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        raise HTTPException(404, "Agent not found")

    aid = agent.get("agent_id", "")
    uid = current_user["_id"]

    total     = await db.leads.count_documents({"agent_id": aid, "user_id": uid, "outcome": {"$in": ["no_answer", "voicemail"]}})
    sent      = await db.leads.count_documents({"agent_id": aid, "user_id": uid, "azure_whatsapp_sent": True})
    failed    = await db.leads.count_documents({"agent_id": aid, "user_id": uid, "azure_whatsapp_failed": True})

    return {
        "total_no_answer": total,
        "whatsapp_sent": sent,
        "whatsapp_failed": failed,
        "pending": max(0, total - sent - failed),
    }


@router.get("/callback-status/{agent_id}")
async def get_callback_status(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Callback request statistics for an agent."""
    if db is None:
        return {}

    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        raise HTTPException(404, "Agent not found")

    aid = agent.get("agent_id", "")
    uid = current_user["_id"]

    total              = await db.leads.count_documents({"agent_id": aid, "user_id": uid, "outcome": {"$in": ["no_answer", "voicemail"]}})
    callback_requested = await db.leads.count_documents({"agent_id": aid, "user_id": uid, "whatsapp_callback_requested": True})

    return {
        "total_no_answer": total,
        "callback_requested": callback_requested,
        "callback_rate": round(callback_requested / total * 100, 1) if total else 0,
    }