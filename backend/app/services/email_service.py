"""
Email service using Azure Communication Services for professional email campaigns
"""
try:
    from azure.communication.email import EmailClient
    AZURE_EMAIL_AVAILABLE = True
except ImportError:
    print("⚠️  Azure Communication Services not installed. Email functionality will be disabled.")
    AZURE_EMAIL_AVAILABLE = False
    EmailClient = None

from app.core.config import settings
from datetime import datetime
from typing import List, Dict, Any
from bson import ObjectId
import logging

logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        if not AZURE_EMAIL_AVAILABLE:
            print("⚠️  Azure Communication Services not available - Email service disabled")
            self.client = None
            self.email_available = False
            return
            
        try:
            # Azure Communication Services connection string
            self.connection_string = getattr(settings, 'AZURE_EMAIL_CONNECTION_STRING', 
                "endpoint=https://voice-platform-email.unitedstates.communication.azure.com/;accesskey=3qWJq2yJYOykHZcMfYcLIbnfMFCfnCqOxQg7lEpvIE8SqduEKNcMJQQJ99CCACULyCpCMEetAAAAAZCSeu2K")
            self.sender_address = getattr(settings, 'AZURE_EMAIL_SENDER', 
                "DoNotReply@1131eeac-bc0d-4167-b487-924f8c315c8f.azurecomm.net")
            
            self.client = EmailClient.from_connection_string(self.connection_string)
            self.email_available = True
            print("✅ Azure Email Service initialized successfully")
        except Exception as e:
            print(f"DEBUG - Azure Email initialization failed: {str(e)}")
            self.client = None
            self.email_available = False
    
    async def send_follow_up_emails(self, agent_id: str, user_id: str, db) -> Dict[str, Any]:
        """Send professional email follow-up messages to leads who didn't answer"""
        
        if db is None:
            return {"sent": 0, "failed": 0, "message": "Development mode - no database"}
        
        try:
            print(f"DEBUG - Email service called with agent_id: {agent_id}, user_id: {user_id}")
            
            # Find leads that need email follow-up (broader criteria)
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
                "email_sent": {"$ne": True},  # Haven't sent email yet
                "email": {"$exists": True, "$ne": ""}  # Must have email address
            }).to_list(length=None)
            
            print(f"DEBUG - Found {len(no_answer_leads)} leads with email addresses for follow-up")
            
            if not no_answer_leads:
                return {"sent": 0, "failed": 0, "message": "No leads found that need email follow-up"}
            
            # Get agent and business info
            user_object_id = ObjectId(user_id) if isinstance(user_id, str) and len(user_id) == 24 else user_id
            
            agent = await db.agents.find_one({"agent_id": agent_id})
            user = await db.users.find_one({"_id": user_object_id})
            
            business_name = user.get("business_name", "Our Business") if user else "Our Business"
            campaign_name = agent.get("campaign_name", "our offer") if agent else "our offer"
            
            # Get agent's language and script for personalized messaging
            agent_language = agent.get("language", "English") if agent else "English"
            agent_script = agent.get("script", "") if agent else ""
            
            print(f"DEBUG - Business: {business_name}, Campaign: {campaign_name}")
            print(f"DEBUG - Agent language: {agent_language}")
            print(f"DEBUG - Agent script available: {bool(agent_script)}")
            
            sent_count = 0
            failed_count = 0
            
            for lead in no_answer_leads:
                try:
                    # Create professional email content
                    email_content = self._create_email_content(
                        lead_name=lead.get("name", ""),
                        lead_email=lead.get("email", ""),
                        business_name=business_name,
                        campaign_name=campaign_name,
                        language=agent_language,
                        script_context=agent_script
                    )
                    
                    print(f"DEBUG - Sending email to {lead.get('name', 'Unknown')} ({lead.get('email', 'Unknown')})")
                    
                    if not self.email_available:
                        # Development mode
                        message_id = f"email_sim_{lead['_id']}"
                        email_status = "sent"
                    else:
                        # Send actual email
                        message = {
                            "senderAddress": self.sender_address,
                            "recipients": {
                                "to": [{"address": lead['email']}]
                            },
                            "content": {
                                "subject": email_content["subject"],
                                "plainText": email_content["plain_text"],
                                "html": email_content["html"]
                            }
                        }
                        
                        poller = self.client.begin_send(message)
                        result = poller.result()
                        # Handle both dict and object response formats
                        if isinstance(result, dict):
                            message_id = result.get('id', 'unknown')
                            email_status = result.get('status', 'sent').lower()
                        else:
                            message_id = getattr(result, 'message_id', 'unknown')
                            email_status = getattr(result, 'status', 'sent').lower()
                    
                    # Update lead with email info
                    await db.leads.update_one(
                        {"_id": lead["_id"]},
                        {"$set": {
                            "email_sent": True,
                            "email_message_id": message_id,
                            "email_status": email_status,
                            "email_sent_at": datetime.utcnow(),
                            "email_subject": email_content["subject"],
                            "email_language": agent_language
                        }}
                    )
                    
                    sent_count += 1
                    print(f"DEBUG - Email sent successfully: {message_id}")
                    
                except Exception as e:
                    failed_count += 1
                    print(f"DEBUG - Failed to send email to {lead.get('name', 'Unknown')}: {str(e)}")
                    
                    await db.leads.update_one(
                        {"_id": lead["_id"]},
                        {"$set": {
                            "email_failed": True,
                            "email_error": str(e),
                            "email_attempted_at": datetime.utcnow()
                        }}
                    )
            
            return {
                "sent": sent_count,
                "failed": failed_count,
                "total_leads": len(no_answer_leads),
                "message": f"Email follow-up sent to {sent_count} leads" + (f", {failed_count} failed" if failed_count > 0 else ""),
                "demo_mode": not self.email_available,
                "language": agent_language,
                "sample_subject": email_content["subject"] if 'email_content' in locals() else "Sample email would be sent"
            }
            
        except Exception as e:
            print(f"DEBUG - Email service error: {str(e)}")
            return {"sent": 0, "failed": 0, "error": str(e)}
    
    def _create_email_content(self, lead_name: str, lead_email: str, business_name: str, 
                            campaign_name: str, language: str = "English", script_context: str = "") -> Dict[str, str]:
        """Create professional email content in the specified language"""
        
        # Extract key points from script if available
        offer_details = self._extract_offer_from_script(script_context) if script_context else campaign_name
        
        if language.lower() in ["hindi", "हिंदी"]:
            return self._create_hindi_email(lead_name, business_name, offer_details)
        elif language.lower() in ["english", "अंग्रेजी"]:
            return self._create_english_email(lead_name, business_name, offer_details)
        elif language.lower() in ["hinglish", "हिंग्लिश"]:
            return self._create_hinglish_email(lead_name, business_name, offer_details)
        else:
            # Default to English
            return self._create_english_email(lead_name, business_name, offer_details)
    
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
    
    def _create_english_email(self, lead_name: str, business_name: str, offer_details: str) -> Dict[str, str]:
        """Create professional email in English"""
        
        subject = f"Follow-up: {offer_details.title()} from {business_name}"
        
        greeting = f"Dear {lead_name}," if lead_name else "Dear Valued Customer,"
        
        plain_text = f"""{greeting}

I hope this email finds you well.

We recently tried to reach you regarding our {offer_details} at {business_name}, but were unable to connect with you at that time.

We understand that timing is important, and we don't want you to miss out on this opportunity. Our {offer_details} has helped many individuals achieve their goals, and we believe it could be valuable for you as well.

Key Benefits:
• Personalized approach tailored to your needs
• Expert guidance from experienced professionals
• Flexible scheduling to accommodate your availability
• Proven track record of success

If you're interested in learning more or would like to schedule a convenient time to discuss this opportunity, please feel free to:

📞 Call us back at your convenience
📧 Reply to this email with your preferred contact time
💬 Send us a message via WhatsApp

We respect your time and privacy. If you're not interested, simply reply with "UNSUBSCRIBE" and we'll remove you from our contact list.

Thank you for your time and consideration.

Best regards,
{business_name} Team

---
This email was sent because you expressed interest in our services. If you believe this was sent in error, please contact us immediately."""
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{subject}</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="margin: 0; font-size: 24px;">{business_name}</h1>
        <p style="margin: 10px 0 0 0; opacity: 0.9;">Professional Services & Solutions</p>
    </div>
    
    <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e9ecef;">
        <p style="font-size: 16px; margin-bottom: 20px;">{greeting}</p>
        
        <p>I hope this email finds you well.</p>
        
        <p>We recently tried to reach you regarding our <strong>{offer_details}</strong> at {business_name}, but were unable to connect with you at that time.</p>
        
        <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #667eea;">
            <h3 style="color: #667eea; margin-top: 0;">Key Benefits:</h3>
            <ul style="margin: 0; padding-left: 20px;">
                <li>Personalized approach tailored to your needs</li>
                <li>Expert guidance from experienced professionals</li>
                <li>Flexible scheduling to accommodate your availability</li>
                <li>Proven track record of success</li>
            </ul>
        </div>
        
        <p>If you're interested in learning more, please feel free to:</p>
        
        <div style="background: white; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <p style="margin: 5px 0;"><strong>📞 Call us back</strong> at your convenience</p>
            <p style="margin: 5px 0;"><strong>📧 Reply to this email</strong> with your preferred contact time</p>
            <p style="margin: 5px 0;"><strong>💬 Send us a message</strong> via WhatsApp</p>
        </div>
        
        <div style="background: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; border-radius: 8px; margin: 20px 0;">
            <p style="margin: 0; font-size: 14px; color: #856404;">
                <strong>Privacy Notice:</strong> We respect your time and privacy. If you're not interested, simply reply with "UNSUBSCRIBE" and we'll remove you from our contact list.
            </p>
        </div>
        
        <p style="margin-top: 30px;">Thank you for your time and consideration.</p>
        
        <p><strong>Best regards,<br>{business_name} Team</strong></p>
        
        <hr style="border: none; border-top: 1px solid #e9ecef; margin: 30px 0;">
        
        <p style="font-size: 12px; color: #6c757d; text-align: center;">
            This email was sent because you expressed interest in our services.<br>
            If you believe this was sent in error, please contact us immediately.
        </p>
    </div>
</body>
</html>"""
        
        return {
            "subject": subject,
            "plain_text": plain_text,
            "html": html
        }
    
    def _create_hindi_email(self, lead_name: str, business_name: str, offer_details: str) -> Dict[str, str]:
        """Create professional email in Hindi"""
        
        subject = f"अनुवर्ती संपर्क: {business_name} से {offer_details}"
        
        greeting = f"प्रिय {lead_name}," if lead_name else "प्रिय ग्राहक,"
        
        plain_text = f"""{greeting}

आशा है आप स्वस्थ और प्रसन्न होंगे।

हमने हाल ही में {business_name} की {offer_details} के संबंध में आपसे संपर्क करने का प्रयास किया था, लेकिन उस समय आपसे बात नहीं हो सकी।

हम समझते हैं कि समय महत्वपूर्ण है, और हम नहीं चाहते कि आप इस अवसर को गंवाएं।

मुख्य लाभ:
• आपकी आवश्यकताओं के अनुसार व्यक्तिगत दृष्टिकोण
• अनुभवी पेशेवरों से विशेषज्ञ मार्गदर्शन
• आपकी सुविधा के अनुसार लचीला समय
• सफलता का सिद्ध रिकॉर्ड

यदि आप अधिक जानने में रुचि रखते हैं:

📞 अपनी सुविधा के अनुसार हमें कॉल करें
📧 अपने पसंदीदा संपर्क समय के साथ इस ईमेल का उत्तर दें
💬 व्हाट्सऐप के माध्यम से संदेश भेजें

धन्यवाद,
{business_name} टीम"""
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{subject}</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="margin: 0; font-size: 24px;">{business_name}</h1>
    </div>
    
    <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e9ecef;">
        <p>{greeting}</p>
        <p>हमने हाल ही में आपसे <strong>{offer_details}</strong> के संबंध में संपर्क करने का प्रयास किया था।</p>
        <p>यदि आप रुचि रखते हैं तो कृपया हमसे संपर्क करें।</p>
        <p><strong>धन्यवाद,<br>{business_name} टीम</strong></p>
    </div>
</body>
</html>"""
        
        return {
            "subject": subject,
            "plain_text": plain_text,
            "html": html
        }
    
    def _create_hinglish_email(self, lead_name: str, business_name: str, offer_details: str) -> Dict[str, str]:
        """Create professional email in Hinglish"""
        
        subject = f"Follow-up: {business_name} se {offer_details} ke baare mein"
        
        greeting = f"Dear {lead_name}," if lead_name else "Dear Customer,"
        
        plain_text = f"""{greeting}

Hope aap well hain!

Humne recently aapko {business_name} ki {offer_details} ke baare mein call kiya tha, but connect nahi ho sake the.

Hum samajhte hain ki timing important hai, aur hum nahi chahte ki aap is opportunity ko miss karein.

Key Benefits:
• Aapki needs ke according personalized approach
• Experienced professionals se expert guidance
• Flexible scheduling jo aapki availability ke according ho
• Proven success record

Agar aap interested hain to please feel free to:

📞 Apni convenience ke according call back kariye
📧 Is email ka reply kariye apne preferred time ke saath
💬 WhatsApp pe message bhejiye

Thank you for your time!

Best regards,
{business_name} Team"""
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{subject}</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="margin: 0; font-size: 24px;">{business_name}</h1>
    </div>
    
    <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e9ecef;">
        <p>{greeting}</p>
        <p>Humne recently aapko <strong>{offer_details}</strong> ke baare mein call kiya tha.</p>
        <p>Agar aap interested hain to please contact kariye!</p>
        <p><strong>Best regards,<br>{business_name} Team</strong></p>
    </div>
</body>
</html>"""
        
        return {
            "subject": subject,
            "plain_text": plain_text,
            "html": html
        }

# Global instance
email_service = EmailService()

# Add campaign email method to the service
def _create_campaign_email_content(self, lead_name: str, business_name: str, 
                                 campaign_name: str, language: str = "English", script_context: str = ""):
    """Create professional campaign email content"""
    offer_details = self._extract_offer_from_script(script_context) if script_context else campaign_name
    
    subject = f"Exclusive Opportunity: {offer_details.title()} from {business_name}"
    greeting = f"Dear {lead_name}," if lead_name else "Dear Valued Customer,"
    
    plain_text = f"""{greeting}

At {business_name}, we have an exclusive {offer_details} for you.

Contact us to learn more!

Best regards,
{business_name} Team"""
    
    html = f"""<html><body style="font-family: Arial, sans-serif;">
<div style="background: #4f46e5; color: white; padding: 30px; text-align: center;">
    <h1>{business_name}</h1>
</div>
<div style="padding: 30px;">
    <p>{greeting}</p>
    <p>We have an exclusive <strong>{offer_details}</strong> for you.</p>
    <p>Contact us to learn more!</p>
    <p><strong>Best regards,<br>{business_name} Team</strong></p>
</div>
</body></html>"""
    
    return {"subject": subject, "plain_text": plain_text, "html": html}

# Bind the method to the EmailService class
EmailService._create_campaign_email_content = _create_campaign_email_content