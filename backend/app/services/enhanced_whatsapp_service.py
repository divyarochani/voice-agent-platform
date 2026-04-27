"""
Enhanced WhatsApp messaging service using Azure Communication Services
"""
from app.services.azure_whatsapp_service import azure_whatsapp_service
from app.core.config import settings
from datetime import datetime
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class EnhancedWhatsAppService:
    def __init__(self):
        """Initialize Enhanced WhatsApp Service with Azure Communication Services"""
        self.azure_service = azure_whatsapp_service
        logger.info("✅ Enhanced WhatsApp Service initialized with Azure Communication Services")
    
    async def send_follow_up_messages(self, agent_id: str, user_id: str, db) -> Dict[str, Any]:
        """Send WhatsApp follow-up messages to leads who didn't answer using Azure Communication Services"""
        
        if db is None:
            return {"sent": 0, "failed": 0, "message": "Development mode - no database"}
        
        try:
            logger.info(f"🚀 Starting WhatsApp follow-up for agent: {agent_id}, user: {user_id}")
            
            # Find leads that need WhatsApp follow-up (broader criteria)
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
                "azure_whatsapp_sent": {"$ne": True}  # Haven't sent Azure WhatsApp yet
            }).to_list(length=None)
            
            logger.info(f"📋 Found {len(no_answer_leads)} leads needing WhatsApp follow-up")
            
            if not no_answer_leads:
                return {"sent": 0, "failed": 0, "message": "No leads found that need WhatsApp follow-up"}
            
            # Get agent and business info for personalized message
            from bson import ObjectId
            
            # Convert user_id to ObjectId if it's a string
            user_object_id = ObjectId(user_id) if isinstance(user_id, str) and len(user_id) == 24 else user_id
            
            agent = await db.agents.find_one({"agent_id": agent_id})
            user = await db.users.find_one({"_id": user_object_id})
            
            logger.info(f"👤 Agent found: {agent is not None}")
            logger.info(f"🏢 User found: {user is not None}")
            
            business_name = user.get("business_name", "our business") if user else "our business"
            campaign_name = agent.get("campaign_name", "our offer") if agent else "our offer"
            
            # Get agent's language and script for personalized messaging
            agent_language = agent.get("language", "English") if agent else "English"
            agent_script = agent.get("script", "") if agent else ""
            
            logger.info(f"🏢 Business: {business_name}")
            logger.info(f"📢 Campaign: {campaign_name}")
            logger.info(f"🌐 Language: {agent_language}")
            
            sent_count = 0
            failed_count = 0
            
            for lead in no_answer_leads:
                try:
                    # Create personalized message using agent's language and script
                    message_text = self._create_follow_up_message(
                        lead_name=lead.get("name", ""),
                        business_name=business_name,
                        campaign_name=campaign_name,
                        language=agent_language,
                        script_context=agent_script
                    )
                    
                    logger.info(f"📱 Sending WhatsApp to {lead.get('name', 'Unknown')} ({lead.get('phone', 'Unknown')})")
                    
                    # Send message using Azure Communication Services
                    result = await self.azure_service.send_text_message(
                        to_phone=lead['phone'],
                        message=message_text
                    )
                    
                    if result.get('success'):
                        # Update lead with WhatsApp info
                        await db.leads.update_one(
                            {"_id": lead["_id"]},
                            {"$set": {
                                "azure_whatsapp_sent": True,
                                "azure_whatsapp_message_id": result.get('message_id'),
                                "azure_whatsapp_status": "sent",
                                "azure_whatsapp_sent_at": datetime.utcnow(),
                                "azure_whatsapp_message": message_text,
                                "azure_whatsapp_language": agent_language,
                                "azure_whatsapp_to": result.get('to')
                            }}
                        )
                        
                        sent_count += 1
                        logger.info(f"✅ WhatsApp sent successfully: {result.get('message_id')}")
                    else:
                        raise Exception(result.get('error', 'Unknown error'))
                    
                except Exception as e:
                    failed_count += 1
                    logger.error(f"❌ Failed to send WhatsApp to {lead.get('name', 'Unknown')}: {str(e)}")
                    
                    # Update lead with failure info
                    await db.leads.update_one(
                        {"_id": lead["_id"]},
                        {"$set": {
                            "azure_whatsapp_failed": True,
                            "azure_whatsapp_error": str(e),
                            "azure_whatsapp_attempted_at": datetime.utcnow()
                        }}
                    )
            
            return {
                "sent": sent_count,
                "failed": failed_count,
                "total_leads": len(no_answer_leads),
                "message": f"Azure WhatsApp follow-up sent to {sent_count} leads" + (f", {failed_count} failed" if failed_count > 0 else ""),
                "service": "Azure Communication Services",
                "language": agent_language,
                "sample_message": message_text if 'message_text' in locals() else "Sample message would be sent"
            }
            
        except Exception as e:
            logger.error(f"❌ Enhanced WhatsApp service error: {str(e)}")
            import traceback
            traceback.print_exc()
            return {"sent": 0, "failed": 0, "error": str(e)}
    
    def _create_follow_up_message(self, lead_name: str, business_name: str, campaign_name: str, language: str = "English", script_context: str = "") -> str:
        """Create a personalized follow-up message in the specified language"""
        
        # Extract key points from script if available
        offer_details = self._extract_offer_from_script(script_context) if script_context else campaign_name
        
        if language.lower() in ["hindi", "हिंदी"]:
            return self._create_hindi_message(lead_name, business_name, offer_details)
        elif language.lower() in ["english", "अंग्रेजी"]:
            return self._create_english_message(lead_name, business_name, offer_details)
        elif language.lower() in ["hinglish", "हिंग्लिश"]:
            return self._create_hinglish_message(lead_name, business_name, offer_details)
        else:
            # Default to English
            return self._create_english_message(lead_name, business_name, offer_details)
    
    def _extract_offer_from_script(self, script: str) -> str:
        """Extract key offer details from the agent script"""
        script_lower = script.lower()
        
        # Look for discount/offer patterns
        if "%" in script or "discount" in script_lower or "off" in script_lower:
            import re
            discount_match = re.search(r'(\d+)%?\s*(off|discount)', script_lower)
            if discount_match:
                return f"{discount_match.group(1)}% discount offer"
        
        # Look for course/class patterns
        if "course" in script_lower or "class" in script_lower:
            return "course enrollment opportunity"
        
        # Look for consultation patterns
        if "consultation" in script_lower or "demo" in script_lower:
            return "free consultation offer"
        
        # Default fallback
        return "special offer"
    
    def _create_hindi_message(self, lead_name: str, business_name: str, offer_details: str) -> str:
        """Create WhatsApp message in Hindi"""
        greeting = f"नमस्ते {lead_name}!" if lead_name else "नमस्ते!"
        
        message = f"""{greeting}

{business_name} की तरफ से {offer_details} के बारे में कॉल किया था, लेकिन आप उपलब्ध नहीं थे।

क्या आप रुचि रखते हैं? 
• हाँ - तुरंत कॉल बैक के लिए "CALL ME" भेजें
• जानकारी - अधिक विवरण के लिए "YES" भेजें  
• रुकें - "STOP" भेजें

धन्यवाद!
{business_name}

📞 Powered by Azure Communication Services"""
        
        return message
    
    def _create_english_message(self, lead_name: str, business_name: str, offer_details: str) -> str:
        """Create WhatsApp message in English"""
        greeting = f"Hello {lead_name}!" if lead_name else "Hello!"
        
        message = f"""{greeting}

{business_name} called about {offer_details} but you were unavailable.

Are you interested?
• Reply "CALL ME" for instant callback
• Reply "YES" for more details
• Reply "STOP" to unsubscribe

Thanks!
{business_name}

📞 Powered by Azure Communication Services"""
        
        return message
    
    def _create_hinglish_message(self, lead_name: str, business_name: str, offer_details: str) -> str:
        """Create WhatsApp message in Hinglish"""
        greeting = f"Namaste {lead_name}!" if lead_name else "Namaste!"
        
        message = f"""{greeting}

{business_name} ne {offer_details} ke liye call kiya tha but aap available nahi the.

Kya aap interested hain?
• "CALL ME" reply kariye instant callback ke liye
• "YES" reply kariye more details ke liye
• "STOP" reply kariye to unsubscribe

Thanks!
{business_name}

📞 Powered by Azure Communication Services"""
        
        return message

# Global instance
enhanced_whatsapp_service = EnhancedWhatsAppService()