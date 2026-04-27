from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user
from app.core.database import get_db
from app.services.survey_service import survey_service
from app.models.survey import SurveyGenerateRequest
from bson import ObjectId
from typing import Dict, Any
from datetime import datetime

router = APIRouter(prefix="/api/survey", tags=["survey"])

@router.post("/generate/{agent_id}")
async def generate_survey(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Generate business-specific survey questions for an agent"""
    
    print(f"DEBUG - generate_survey called with agent_id: {agent_id}")
    print(f"DEBUG - current_user: {current_user}")
    print(f"DEBUG - db available: {db is not None}")
    
    if db is None:
        return {
            "questions": survey_service._get_default_questions("Demo Business", "Service"),
            "google_form_url": "https://docs.google.com/forms/create",
            "message": "Development mode - using default questions"
        }
    
    try:
        # Get agent details - handle both ObjectId and agent_id string
        print(f"DEBUG - Searching for agent with: {agent_id}")
        
        # Try to find by agent_id string first (e.g., AGT-COF-001)
        agent = await db.agents.find_one({"agent_id": agent_id, "user_id": current_user["_id"]})
        
        # If not found, try by MongoDB _id (ObjectId)
        if not agent and len(agent_id) == 24:
            try:
                agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
                print(f"DEBUG - Found agent by ObjectId: {agent.get('agent_id') if agent else 'None'}")
            except:
                pass
        
        if not agent:
            print(f"DEBUG - Agent not found for: {agent_id}")
            raise HTTPException(404, "Agent not found")
        
        # Get business profile
        user = await db.users.find_one({"_id": ObjectId(current_user["_id"])})
        if not user:
            raise HTTPException(404, "User not found")
        
        business_name = user.get("business_name", "Our Business")
        business_type = user.get("business_type", "Service")
        business_description = user.get("business_description", "")
        campaign_name = agent.get("campaign_name", "Campaign")
        agent_script = agent.get("script", "")
        
        # Generate questions using LLM
        questions = await survey_service.generate_survey_questions(
            business_name=business_name,
            business_type=business_type,
            business_description=business_description,
            campaign_name=campaign_name,
            agent_script=agent_script
        )
        
        # Save survey template to database first (to get survey_id)
        survey_template = {
            "agent_id": agent.get("agent_id"),  # Use actual agent_id string (AGT-COF-001)
            "agent_object_id": agent_id,  # Also store the ObjectId for reference
            "user_id": current_user["_id"],
            "business_name": business_name,
            "questions": questions,
            "created_at": datetime.utcnow()
        }
        
        result = await db.survey_templates.insert_one(survey_template)
        survey_id = str(result.inserted_id)
        
        # Create custom survey form URL with the survey_id
        google_form_url = survey_service.create_google_form_url(survey_id, business_name)
        
        # Update the template with the URL
        await db.survey_templates.update_one(
            {"_id": result.inserted_id},
            {"$set": {"google_form_url": google_form_url}}
        )
        
        return {
            "survey_id": survey_id,
            "questions": questions,
            "google_form_url": google_form_url,
            "message": f"Generated {len(questions)} survey questions"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to generate survey: {str(e)}")

@router.get("/template/{agent_id}")
async def get_survey_template(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Get existing survey template for an agent"""
    
    if db is None:
        return {
            "questions": survey_service._get_default_questions("Demo Business", "Service"),
            "google_form_url": "https://docs.google.com/forms/create"
        }
    
    try:
        template = await db.survey_templates.find_one({
            "agent_id": agent_id,
            "user_id": current_user["_id"]
        })
        
        if not template:
            raise HTTPException(404, "Survey template not found. Generate one first.")
        
        template["_id"] = str(template["_id"])
        return template
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to get survey template: {str(e)}")

@router.post("/send/{agent_id}")
async def send_survey_to_leads(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Send survey to interested leads via Email"""
    
    if db is None:
        return {
            "sent": 0,
            "message": "Development mode - no database"
        }
    
    try:
        # Get actual agent_id string (AGT-COF-001) from ObjectId if needed
        actual_agent_id = agent_id
        print(f"DEBUG - Input agent_id: {agent_id}, length: {len(agent_id)}")
        
        if len(agent_id) == 24:
            try:
                print(f"DEBUG - Trying to convert ObjectId to agent_id string")
                agent_obj = await db.agents.find_one({"_id": ObjectId(agent_id)})
                if agent_obj:
                    actual_agent_id = agent_obj.get("agent_id", agent_id)
                    print(f"DEBUG - Converted to agent_id: {actual_agent_id}")
                else:
                    print(f"DEBUG - No agent found with ObjectId")
            except Exception as e:
                print(f"DEBUG - Error converting: {str(e)}")
        
        print(f"DEBUG - Sending survey for agent_id: {actual_agent_id}")
        
        # Get survey template
        template = await db.survey_templates.find_one({
            "agent_id": actual_agent_id,
            "user_id": current_user["_id"]
        })
        
        if not template:
            raise HTTPException(404, "Survey template not found. Generate one first.")
        
        google_form_url = template.get("google_form_url", "")
        questions = template.get("questions", [])
        
        # Find interested leads who haven't received survey and have email
        leads = await db.leads.find({
            "agent_id": actual_agent_id,
            "user_id": current_user["_id"],
            "outcome": "interested",
            "survey_sent": {"$ne": True},
            "email": {"$exists": True, "$ne": ""}  # Must have email
        }).to_list(length=None)
        
        print(f"DEBUG - Found {len(leads)} leads to send survey")
        
        if not leads:
            return {
                "sent": 0,
                "message": "No interested leads with email found to send survey"
            }
        
        # Get business and agent info
        user_object_id = ObjectId(current_user["_id"]) if isinstance(current_user["_id"], str) and len(current_user["_id"]) == 24 else current_user["_id"]
        
        agent = await db.agents.find_one({"agent_id": actual_agent_id})
        user = await db.users.find_one({"_id": user_object_id})
        
        business_name = user.get("business_name", "Our Business") if user else "Our Business"
        campaign_name = agent.get("campaign_name", "our campaign") if agent else "our campaign"
        agent_language = agent.get("language", "English") if agent else "English"
        
        # Send survey via Email
        from app.services.email_service import email_service
        
        sent_count = 0
        failed_count = 0
        
        for lead in leads:
            try:
                # Create survey email content
                email_content = _create_survey_email(
                    lead_name=lead.get("name", ""),
                    business_name=business_name,
                    campaign_name=campaign_name,
                    google_form_url=google_form_url,
                    questions=questions,
                    language=agent_language
                )
                
                print(f"DEBUG - Sending survey email to {lead.get('name', 'Unknown')} ({lead.get('email', 'Unknown')})")
                
                if not email_service.email_available:
                    # Development mode
                    message_id = f"survey_email_sim_{lead['_id']}"
                    email_status = "sent"
                else:
                    # Send actual email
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
                    
                    if isinstance(result, dict):
                        message_id = result.get('id', 'unknown')
                        email_status = result.get('status', 'sent').lower()
                    else:
                        message_id = getattr(result, 'message_id', 'unknown')
                        email_status = getattr(result, 'status', 'sent').lower()
                
                # Update lead
                await db.leads.update_one(
                    {"_id": lead["_id"]},
                    {"$set": {
                        "survey_sent": True,
                        "survey_sent_at": datetime.utcnow(),
                        "survey_url": google_form_url,
                        "survey_email_id": message_id,
                        "survey_email_status": email_status
                    }}
                )
                
                sent_count += 1
                print(f"DEBUG - Survey email sent successfully: {message_id}")
                
            except Exception as e:
                failed_count += 1
                print(f"Failed to send survey email to {lead.get('name')}: {str(e)}")
                
                await db.leads.update_one(
                    {"_id": lead["_id"]},
                    {"$set": {
                        "survey_email_failed": True,
                        "survey_email_error": str(e),
                        "survey_email_attempted_at": datetime.utcnow()
                    }}
                )
                continue
        
        return {
            "sent": sent_count,
            "failed": failed_count,
            "total_leads": len(leads),
            "message": f"Survey email sent to {sent_count} interested leads" + (f", {failed_count} failed" if failed_count > 0 else ""),
            "demo_mode": not email_service.email_available
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to send surveys: {str(e)}")

def _create_survey_email(lead_name: str, business_name: str, campaign_name: str, 
                        google_form_url: str, questions: list, language: str = "English") -> dict:
    """Create survey email content"""
    
    subject = f"We'd Love Your Feedback! - {business_name}"
    greeting = f"Dear {lead_name}," if lead_name else "Dear Valued Customer,"
    
    # Create questions list for email
    questions_html = ""
    for i, q in enumerate(questions[:5], 1):
        questions_html += f"<li style='margin: 10px 0;'>{q.get('question', '')}</li>"
    
    plain_text = f"""{greeting}

Thank you for showing interest in {campaign_name} from {business_name}!

We value your feedback and would love to hear about your experience. We've prepared a quick 5-question survey that takes just 2 minutes to complete.

Click here to take the survey:
{google_form_url}

Your honest feedback helps us improve our services and serve you better.

Questions Preview:
1. {questions[0].get('question', '') if len(questions) > 0 else 'Your satisfaction rating'}
2. {questions[1].get('question', '') if len(questions) > 1 else 'Improvement suggestions'}
3. {questions[2].get('question', '') if len(questions) > 2 else 'Overall experience'}
4. {questions[3].get('question', '') if len(questions) > 3 else 'Recommendation likelihood'}
5. {questions[4].get('question', '') if len(questions) > 4 else 'Additional feedback'}

Thank you for your time!

Best regards,
{business_name} Team

---
This survey is optional. Your responses will be kept confidential and used only to improve our services."""
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{subject}</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f5f5f5;">
    <div style="background: linear-gradient(135deg, #9333ea 0%, #ec4899 100%); color: white; padding: 40px 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="margin: 0; font-size: 28px;">📋 Customer Feedback Survey</h1>
        <p style="margin: 15px 0 0 0; font-size: 16px; opacity: 0.95;">{business_name}</p>
    </div>
    
    <div style="background: white; padding: 40px 30px; border-radius: 0 0 10px 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
        <p style="font-size: 16px; margin-bottom: 20px;">{greeting}</p>
        
        <p style="font-size: 15px; line-height: 1.8;">
            Thank you for showing interest in <strong>{campaign_name}</strong>! We value your feedback and would love to hear about your experience.
        </p>
        
        <div style="background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%); padding: 25px; border-radius: 10px; margin: 25px 0; border-left: 5px solid #f59e0b;">
            <p style="margin: 0 0 10px 0; font-size: 16px; font-weight: bold; color: #92400e;">
                ⏱️ Quick & Easy - Just 2 Minutes!
            </p>
            <p style="margin: 0; font-size: 14px; color: #78350f;">
                Your honest feedback helps us improve our services and serve you better.
            </p>
        </div>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{google_form_url}" 
               style="display: inline-block; background: linear-gradient(135deg, #9333ea 0%, #ec4899 100%); color: white; padding: 16px 40px; text-decoration: none; border-radius: 8px; font-size: 18px; font-weight: bold; box-shadow: 0 4px 6px rgba(147, 51, 234, 0.3);">
                📝 Take Survey Now
            </a>
        </div>
        
        <div style="background: #f9fafb; padding: 25px; border-radius: 10px; margin: 25px 0; border: 1px solid #e5e7eb;">
            <h3 style="color: #9333ea; margin-top: 0; font-size: 18px;">📋 Survey Questions Preview:</h3>
            <ol style="margin: 15px 0; padding-left: 25px; color: #4b5563;">
                {questions_html}
            </ol>
        </div>
        
        <div style="background: #ede9fe; border: 2px solid #c4b5fd; padding: 20px; border-radius: 10px; margin: 25px 0;">
            <p style="margin: 0; font-size: 14px; color: #5b21b6;">
                <strong>🔒 Privacy Guaranteed:</strong> Your responses will be kept confidential and used only to improve our services. This survey is completely optional.
            </p>
        </div>
        
        <div style="text-align: center; margin: 30px 0;">
            <p style="font-size: 14px; color: #6b7280; margin: 10px 0;">
                Can't click the button? Copy and paste this link:
            </p>
            <p style="font-size: 12px; color: #9333ea; word-break: break-all; background: #f3f4f6; padding: 10px; border-radius: 5px;">
                {google_form_url}
            </p>
        </div>
        
        <p style="margin-top: 30px; font-size: 15px;">Thank you for your valuable time and feedback!</p>
        
        <p style="font-size: 16px;"><strong>Best regards,<br>{business_name} Team</strong></p>
        
        <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">
        
        <p style="font-size: 12px; color: #9ca3af; text-align: center; line-height: 1.6;">
            This survey was sent because you expressed interest in our services.<br>
            Your feedback is important to us and helps us serve you better.<br>
            If you have any questions, please feel free to contact us.
        </p>
    </div>
    
    <div style="text-align: center; padding: 20px; color: #9ca3af; font-size: 12px;">
        <p style="margin: 5px 0;">© 2024 {business_name}. All rights reserved.</p>
        <p style="margin: 5px 0;">Powered by AI Voice Calling Platform</p>
    </div>
</body>
</html>"""
    
    return {
        "subject": subject,
        "plain_text": plain_text,
        "html": html
    }

@router.post("/response")
async def save_survey_response(
    data: Dict[Any, Any],
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Save survey response from Google Form webhook"""
    
    if db is None:
        return {"saved": False, "message": "Development mode"}
    
    try:
        lead_id = data.get("lead_id")
        agent_id = data.get("agent_id")
        responses = data.get("responses", {})
        
        if not lead_id or not agent_id:
            raise HTTPException(400, "lead_id and agent_id required")
        
        result = await survey_service.save_survey_response(
            db=db,
            lead_id=lead_id,
            agent_id=agent_id,
            business_profile_id=current_user["_id"],
            responses=responses
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to save response: {str(e)}")

@router.get("/responses/{agent_id}")
async def get_survey_responses(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Get all survey responses for an agent"""
    
    if db is None:
        return {"responses": [], "total": 0}
    
    try:
        responses = await db.survey_responses.find({
            "agent_id": agent_id,
            "business_profile_id": current_user["_id"]
        }).to_list(length=None)
        
        for r in responses:
            r["_id"] = str(r["_id"])
        
        return {
            "responses": responses,
            "total": len(responses)
        }
        
    except Exception as e:
        raise HTTPException(500, f"Failed to get responses: {str(e)}")

@router.get("/status/{agent_id}")
async def get_survey_status(
    agent_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Get survey status for an agent"""
    
    if db is None:
        return {
            "survey_generated": False,
            "surveys_sent": 0,
            "responses_received": 0,
            "pending": 0,
            "total_with_email": 0
        }
    
    try:
        # Get actual agent_id string (AGT-COF-001) from ObjectId if needed
        actual_agent_id = agent_id
        if len(agent_id) == 24:
            try:
                agent = await db.agents.find_one({"_id": ObjectId(agent_id)})
                if agent:
                    actual_agent_id = agent.get("agent_id", agent_id)
            except:
                pass
        
        print(f"DEBUG - Survey status for agent_id: {actual_agent_id}")
        
        # Check if survey template exists
        template = await db.survey_templates.find_one({
            "agent_id": actual_agent_id,
            "user_id": current_user["_id"]
        })
        
        survey_generated = template is not None
        
        # Count surveys sent
        surveys_sent = await db.leads.count_documents({
            "agent_id": actual_agent_id,
            "user_id": current_user["_id"],
            "survey_sent": True
        })
        
        # Count responses received
        responses_received = await db.survey_responses.count_documents({
            "agent_id": actual_agent_id,
            "business_profile_id": current_user["_id"]
        })
        
        # Count interested leads with email who haven't received survey
        pending = await db.leads.count_documents({
            "agent_id": actual_agent_id,
            "user_id": current_user["_id"],
            "outcome": "interested",
            "survey_sent": {"$ne": True},
            "email": {"$exists": True, "$ne": ""}
        })
        
        # Count total interested leads with email
        total_with_email = await db.leads.count_documents({
            "agent_id": actual_agent_id,
            "user_id": current_user["_id"],
            "outcome": "interested",
            "email": {"$exists": True, "$ne": ""}
        })
        
        print(f"DEBUG - Survey status: generated={survey_generated}, pending={pending}, total_with_email={total_with_email}")
        
        return {
            "survey_generated": survey_generated,
            "surveys_sent": surveys_sent,
            "responses_received": responses_received,
            "pending": pending,
            "total_with_email": total_with_email,
            "response_rate": round((responses_received / surveys_sent * 100) if surveys_sent > 0 else 0, 1)
        }
        
    except Exception as e:
        raise HTTPException(500, f"Failed to get survey status: {str(e)}")
