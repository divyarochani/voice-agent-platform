from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user
from app.core.database import get_db
from app.services.email_service import email_service
from bson import ObjectId
from datetime import datetime

router = APIRouter(prefix="/api/email", tags=["email"])

@router.post("/send-follow-up/{agent_id}")
async def send_email_follow_up(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Send email follow-up messages to leads who didn't answer"""
    
    print(f"DEBUG - Email API called with agent_id: {agent_id}")
    print(f"DEBUG - Current user: {current_user.get('_id', 'Unknown')}")
    
    if db is None:
        return {
            "sent": 0,
            "failed": 0,
            "message": "Development mode - Email not available"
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
        
        # Send email messages
        result = await email_service.send_follow_up_emails(
            agent_id=agent_string_id,
            user_id=current_user["_id"],
            db=db
        )
        
        print(f"DEBUG - Email result: {result}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"DEBUG - Email API error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(500, f"Failed to send email messages: {str(e)}")

@router.get("/status/{agent_id}")
async def get_email_status(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Get email sending status for an agent"""
    
    if db is None:
        return {
            "total_no_answer": 0,
            "total_with_email": 0,
            "email_sent": 0,
            "email_failed": 0,
            "pending": 0
        }
    
    try:
        # Verify agent belongs to user
        agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
        if not agent:
            raise HTTPException(404, "Agent not found")
        
        agent_string_id = agent.get("agent_id", "")
        
        # Get email statistics
        total_no_answer = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "outcome": {"$in": ["no_answer", "voicemail"]}
        })
        
        total_with_email = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "outcome": {"$in": ["no_answer", "voicemail"]},
            "email": {"$exists": True, "$ne": ""}
        })
        
        email_sent = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "email_sent": True
        })
        
        email_failed = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "email_failed": True
        })
        
        pending = total_with_email - email_sent - email_failed
        
        return {
            "total_no_answer": total_no_answer,
            "total_with_email": total_with_email,
            "email_sent": email_sent,
            "email_failed": email_failed,
            "pending": pending
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to get email status: {str(e)}")

@router.post("/send-campaign/{agent_id}")
async def send_email_campaign(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Send email campaign to all leads with email addresses"""
    
    print(f"DEBUG - Email campaign API called with agent_id: {agent_id}")
    
    if db is None:
        return {
            "sent": 0,
            "failed": 0,
            "message": "Development mode - Email campaign not available"
        }
    
    try:
        # Verify agent belongs to user
        agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
        if not agent:
            raise HTTPException(404, "Agent not found")
        
        agent_string_id = agent.get("agent_id", "")
        
        # Find all leads with email addresses (not just no-answer)
        leads_with_email = await db.leads.find({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "email": {"$exists": True, "$ne": ""},
            "email_campaign_sent": {"$ne": True}  # Haven't sent campaign email yet
        }).to_list(length=None)
        
        print(f"DEBUG - Found {len(leads_with_email)} leads for email campaign")
        
        if not leads_with_email:
            return {"sent": 0, "failed": 0, "message": "No leads found for email campaign"}
        
        # Get agent and business info
        user_object_id = ObjectId(current_user["_id"]) if isinstance(current_user["_id"], str) else current_user["_id"]
        
        user = await db.users.find_one({"_id": user_object_id})
        business_name = user.get("business_name", "Our Business") if user else "Our Business"
        campaign_name = agent.get("campaign_name", "our offer") if agent else "our offer"
        
        sent_count = 0
        failed_count = 0
        
        for lead in leads_with_email:
            try:
                # Create campaign email content (different from follow-up)
                email_content = email_service._create_campaign_email_content(
                    lead_name=lead.get("name", ""),
                    business_name=business_name,
                    campaign_name=campaign_name,
                    language=agent.get("language", "English"),
                    script_context=agent.get("script", "")
                )
                
                if not email_service.email_available:
                    # Development mode
                    message_id = f"campaign_sim_{lead['_id']}"
                    email_status = "sent"
                else:
                    # Send actual campaign email
                    message = {
                        "senderAddress": email_service.sender_address,
                        "recipients": {
                            "to": [{"address": lead['email']}]
                        },
                        "content": {
                            "subject": email_content["subject"],
                            "plainText": email_content["plain_text"],
                            "html": email_content["html"]
                        }
                    }
                    
                    poller = email_service.client.begin_send(message)
                    result = poller.result()
                    # Handle both dict and object response formats
                    if isinstance(result, dict):
                        message_id = result.get('id', 'unknown')
                        email_status = result.get('status', 'sent').lower()
                    else:
                        message_id = getattr(result, 'message_id', 'unknown')
                        email_status = getattr(result, 'status', 'sent').lower()
                
                # Update lead with campaign email info
                await db.leads.update_one(
                    {"_id": lead["_id"]},
                    {"$set": {
                        "email_campaign_sent": True,
                        "email_campaign_message_id": message_id,
                        "email_campaign_status": email_status,
                        "email_campaign_sent_at": datetime.utcnow(),
                        "email_campaign_subject": email_content["subject"]
                    }}
                )
                
                sent_count += 1
                
            except Exception as e:
                failed_count += 1
                print(f"DEBUG - Failed to send campaign email to {lead.get('name', 'Unknown')}: {str(e)}")
                
                await db.leads.update_one(
                    {"_id": lead["_id"]},
                    {"$set": {
                        "email_campaign_failed": True,
                        "email_campaign_error": str(e),
                        "email_campaign_attempted_at": datetime.utcnow()
                    }}
                )
        
        return {
            "sent": sent_count,
            "failed": failed_count,
            "total_leads": len(leads_with_email),
            "message": f"Email campaign sent to {sent_count} leads" + (f", {failed_count} failed" if failed_count > 0 else ""),
            "demo_mode": not email_service.email_available
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"DEBUG - Email campaign error: {str(e)}")
        raise HTTPException(500, f"Failed to send email campaign: {str(e)}")

@router.get("/campaign-status/{agent_id}")
async def get_email_campaign_status(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Get email campaign status for an agent"""
    
    if db is None:
        return {
            "total_leads": 0,
            "total_with_email": 0,
            "campaign_sent": 0,
            "campaign_failed": 0,
            "pending": 0
        }
    
    try:
        # Verify agent belongs to user
        agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
        if not agent:
            raise HTTPException(404, "Agent not found")
        
        agent_string_id = agent.get("agent_id", "")
        
        # Get campaign statistics
        total_leads = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"]
        })
        
        total_with_email = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "email": {"$exists": True, "$ne": ""}
        })
        
        campaign_sent = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "email_campaign_sent": True
        })
        
        campaign_failed = await db.leads.count_documents({
            "agent_id": agent_string_id,
            "user_id": current_user["_id"],
            "email_campaign_failed": True
        })
        
        pending = total_with_email - campaign_sent - campaign_failed
        
        return {
            "total_leads": total_leads,
            "total_with_email": total_with_email,
            "campaign_sent": campaign_sent,
            "campaign_failed": campaign_failed,
            "pending": pending
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to get email campaign status: {str(e)}")