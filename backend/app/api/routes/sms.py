from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user
from app.core.database import get_db
from app.services.sms_service import sms_service
from bson import ObjectId

router = APIRouter(prefix="/api/sms", tags=["sms"])

@router.post("/send-follow-up/{agent_id}")
async def send_sms_follow_up(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Send SMS follow-up messages to leads who didn't answer"""
    
    print(f"DEBUG - SMS API called with agent_id: {agent_id}")
    print(f"DEBUG - Current user: {current_user.get('_id', 'Unknown')}")
    
    if db is None:
        return {
            "sent": 0,
            "failed": 0,
            "message": "Development mode - SMS not available"
        }
    
    try:
        # Verify agent belongs to user
        agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
        if not agent:
            print(f"DEBUG - Agent not found for user {current_user['_id']}")
            raise HTTPException(404, "Agent not found")
        
        # Get the agent_id string for lead queries
        agent_string_id = agent.get("agent_id", "")
        print(f"DEBUG - Agent string ID: {agent_string_id}")
        
        # Send SMS messages
        result = await sms_service.send_follow_up_sms(
            agent_id=agent_string_id,
            user_id=current_user["_id"],
            db=db
        )
        
        print(f"DEBUG - SMS result: {result}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"DEBUG - SMS API error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(500, f"Failed to send SMS messages: {str(e)}")

@router.get("/status/{agent_id}")
async def get_sms_status(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Get SMS sending status for an agent"""
    
    if db is None:
        return {
            "total_no_answer": 0,
            "sms_sent": 0,
            "sms_failed": 0,
            "pending": 0
        }
    
    try:
        # Verify agent belongs to user
        agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
        if not agent:
            raise HTTPException(404, "Agent not found")
        
        agent_string_id = agent.get("agent_id", "")
        
        # Get SMS statistics (broader criteria for eligible leads)
        total_eligible = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "$or": [
                {"outcome": {"$in": ["no_answer", "voicemail"]}},
                {"status": "calling"},
                {"status": "done", "outcome": {"$exists": False}}
            ]
        })
        
        sms_sent = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "sms_sent": True
        })
        
        sms_failed = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "sms_failed": True
        })
        
        pending = total_eligible - sms_sent - sms_failed
        
        return {
            "total_no_answer": total_eligible,
            "sms_sent": sms_sent,
            "sms_failed": sms_failed,
            "pending": pending
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to get SMS status: {str(e)}")

@router.post("/send-hybrid/{agent_id}")
async def send_hybrid_follow_up(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Send hybrid WhatsApp + SMS follow-up (try WhatsApp first, fallback to SMS)"""
    
    print(f"DEBUG - Hybrid messaging API called with agent_id: {agent_id}")
    
    if db is None:
        return {
            "whatsapp_sent": 0,
            "sms_sent": 0,
            "total_sent": 0,
            "message": "Development mode - messaging not available"
        }
    
    try:
        # Verify agent belongs to user
        agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
        if not agent:
            raise HTTPException(404, "Agent not found")
        
        agent_string_id = agent.get("agent_id", "")
        
        # First try Azure WhatsApp
        from app.services.enhanced_whatsapp_service import enhanced_whatsapp_service
        whatsapp_result = await enhanced_whatsapp_service.send_follow_up_messages(
            agent_id=agent_string_id,
            user_id=current_user["_id"],
            db=db
        )
        
        # Then try SMS for remaining leads
        sms_result = await sms_service.send_follow_up_sms(
            agent_id=agent_string_id,
            user_id=current_user["_id"],
            db=db
        )
        
        total_sent = whatsapp_result.get("sent", 0) + sms_result.get("sent", 0)
        
        return {
            "whatsapp_sent": whatsapp_result.get("sent", 0),
            "sms_sent": sms_result.get("sent", 0),
            "total_sent": total_sent,
            "whatsapp_failed": whatsapp_result.get("failed", 0),
            "sms_failed": sms_result.get("failed", 0),
            "message": f"Hybrid messaging: {whatsapp_result.get('sent', 0)} WhatsApp + {sms_result.get('sent', 0)} SMS = {total_sent} total messages sent",
            "whatsapp_demo_mode": whatsapp_result.get("demo_mode", False),
            "sms_demo_mode": sms_result.get("demo_mode", False)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"DEBUG - Hybrid messaging error: {str(e)}")
        raise HTTPException(500, f"Failed to send hybrid messages: {str(e)}")