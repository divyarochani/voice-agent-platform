"""
SMS service using Twilio as fallback for WhatsApp
"""
from twilio.rest import Client
from app.core.config import settings
from datetime import datetime
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class SMSService:
    def __init__(self):
        try:
            self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            self.from_number = settings.TWILIO_PHONE_NUMBER
            self.twilio_available = True
        except Exception as e:
            print(f"DEBUG - Twilio SMS initialization failed: {str(e)}")
            self.client = None
            self.from_number = None
            self.twilio_available = False
    
    async def send_follow_up_sms(self, agent_id: str, user_id: str, db) -> Dict[str, Any]:
        """Send SMS follow-up messages to leads who didn't answer"""
        
        if db is None:
            return {"sent": 0, "failed": 0, "message": "Development mode - no database"}
        
        try:
            print(f"DEBUG - SMS service called with agent_id: {agent_id}, user_id: {user_id}")
            
            # Find leads that need SMS follow-up (broader criteria)
            no_answer_leads = await db.leads.find({
                "agent_id": agent_id,
                "user_id": user_id,
                "$or": [
                    # Leads with no_answer or voicemail outcome
                    {"outcome": {"$in": ["no_answer", "voicemail"]}},
                    # Leads stuck in calling status (likely didn't answer)
                    {"status": "calling"},
                    # Leads that were called but have no outcome (likely didn't answer)
                    {"status": "done", "outcome": {"$exists": False}}
                ],
                "sms_sent": {"$ne": True}  # Haven't sent SMS yet
            }).to_list(length=None)
            
            print(f"DEBUG - Found {len(no_answer_leads)} leads for SMS")
            
            if not no_answer_leads:
                return {"sent": 0, "failed": 0, "message": "No leads found that need SMS follow-up"}
            
            # Get agent and business info
            from bson import ObjectId
            user_object_id = ObjectId(user_id) if isinstance(user_id, str) and len(user_id) == 24 else user_id
            
            agent = await db.agents.find_one({"agent_id": agent_id})
            user = await db.users.find_one({"_id": user_object_id})
            
            business_name = user.get("business_name", "our business") if user else "our business"
            campaign_name = agent.get("campaign_name", "our offer") if agent else "our offer"
            
            # Get agent's language and script for personalized messaging
            agent_language = agent.get("language", "English") if agent else "English"
            agent_script = agent.get("script", "") if agent else ""
            
            print(f"DEBUG - Agent language: {agent_language}")
            print(f"DEBUG - Agent script available: {bool(agent_script)}")
            
            sent_count = 0
            failed_count = 0
            
            for lead in no_answer_leads:
                try:
                    # Create SMS message using agent's language and script context
                    message_text = self._create_sms_message(
                        lead_name=lead.get("name", ""),
                        business_name=business_name,
                        campaign_name=campaign_name,
                        language=agent_language,
                        script_context=agent_script
                    )
                    
                    print(f"DEBUG - Sending SMS to {lead.get('name', 'Unknown')} ({lead.get('phone', 'Unknown')})")
                    
                    if not self.twilio_available:
                        # Development mode
                        message_sid = f"sms_sim_{lead['_id']}"
                        message_status = "sent"
                    else:
                        # Send actual SMS
                        message = self.client.messages.create(
                            body=message_text,
                            from_=self.from_number,
                            to=lead['phone']
                        )
                        message_sid = message.sid
                        message_status = message.status
                    
                    # Update lead with SMS info
                    await db.leads.update_one(
                        {"_id": lead["_id"]},
                        {"$set": {
                            "sms_sent": True,
                            "sms_message_sid": message_sid,
                            "sms_status": message_status,
                            "sms_sent_at": datetime.utcnow(),
                            "sms_message": message_text,
                            "sms_language": agent_language
                        }}
                    )
                    
                    sent_count += 1
                    print(f"DEBUG - SMS sent successfully: {message_sid}")
                    
                except Exception as e:
                    failed_count += 1
                    print(f"DEBUG - Failed to send SMS to {lead.get('name', 'Unknown')}: {str(e)}")
                    
                    await db.leads.update_one(
                        {"_id": lead["_id"]},
                        {"$set": {
                            "sms_failed": True,
                            "sms_error": str(e),
                            "sms_attempted_at": datetime.utcnow()
                        }}
                    )
            
            return {
                "sent": sent_count,
                "failed": failed_count,
                "total_leads": len(no_answer_leads),
                "message": f"SMS follow-up sent to {sent_count} leads" + (f", {failed_count} failed" if failed_count > 0 else ""),
                "demo_mode": not self.twilio_available,
                "language": agent_language,
                "sample_message": message_text if 'message_text' in locals() else "Sample SMS would be sent"
            }
            
        except Exception as e:
            print(f"DEBUG - SMS service error: {str(e)}")
            return {"sent": 0, "failed": 0, "error": str(e)}
    
    def _create_sms_message(self, lead_name: str, business_name: str, campaign_name: str, language: str = "English", script_context: str = "") -> str:
        """Create SMS message in the specified language using script context"""
        
        # Extract key points from script if available
        offer_details = self._extract_offer_from_script(script_context) if script_context else campaign_name
        
        if language.lower() in ["hindi", "हिंदी"]:
            return self._create_hindi_sms(lead_name, business_name, offer_details)
        elif language.lower() in ["english", "अंग्रेजी"]:
            return self._create_english_sms(lead_name, business_name, offer_details)
        elif language.lower() in ["hinglish", "हिंग्लिश"]:
            return self._create_hinglish_sms(lead_name, business_name, offer_details)
        else:
            # Default to English
            return self._create_english_sms(lead_name, business_name, offer_details)
    
    def _extract_offer_from_script(self, script: str) -> str:
        """Extract key offer details from the agent script"""
        # Simple extraction - look for common offer keywords
        script_lower = script.lower()
        
        # Look for discount/offer patterns
        if "%" in script or "discount" in script_lower or "off" in script_lower:
            # Try to extract percentage or discount info
            import re
            discount_match = re.search(r'(\d+)%?\s*(off|discount)', script_lower)
            if discount_match:
                return f"{discount_match.group(1)}% off offer"
        
        # Look for course/class patterns
        if "course" in script_lower or "class" in script_lower:
            return "course enrollment"
        
        # Look for consultation patterns
        if "consultation" in script_lower or "demo" in script_lower:
            return "free consultation"
        
        # Default fallback
        return "special offer"
    
    def _create_hindi_sms(self, lead_name: str, business_name: str, offer_details: str) -> str:
        """Create SMS in Hindi"""
        greeting = f"नमस्ते {lead_name}!" if lead_name else "नमस्ते!"
        
        message = f"""{greeting}

{business_name} की तरफ से {offer_details} के बारे में कॉल किया था, लेकिन आप उपलब्ध नहीं थे।

क्या आप रुचि रखते हैं? कृपया वापस कॉल करें।

धन्यवाद!"""
        
        return message
    
    def _create_english_sms(self, lead_name: str, business_name: str, offer_details: str) -> str:
        """Create SMS in English"""
        greeting = f"Hi {lead_name}!" if lead_name else "Hi!"
        
        message = f"""{greeting}

{business_name} called about {offer_details} but you were unavailable.

Interested? Please call back or reply.

Thanks!"""
        
        return message
    
    def _create_hinglish_sms(self, lead_name: str, business_name: str, offer_details: str) -> str:
        """Create SMS in Hinglish (Hindi + English mix)"""
        greeting = f"Namaste {lead_name}!" if lead_name else "Namaste!"
        
        message = f"""{greeting}

{business_name} ne {offer_details} ke liye call kiya tha but aap available nahi the.

Interested hai? Please call back kijiye.

Thanks!"""
        
        return message

# Global instance
sms_service = SMSService()