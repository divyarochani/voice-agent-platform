"""
Azure WhatsApp Template Service - Works even without display name approval
"""
from app.services.azure_whatsapp_service import azure_whatsapp_service
from app.core.config import settings
from datetime import datetime
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class AzureWhatsAppTemplateService:
    def __init__(self):
        """Initialize Azure WhatsApp Template Service"""
        self.azure_service = azure_whatsapp_service
        logger.info("✅ Azure WhatsApp Template Service initialized")
    
    async def send_follow_up_template(self, to_phone: str, lead_name: str, business_name: str, offer_details: str) -> Dict[str, Any]:
        """Send follow-up template message (works even without display name approval)"""
        
        try:
            # Use a simple approved template (you need to create this in Meta Business Manager)
            template_name = "hello_world"  # This is a default template that's usually pre-approved
            template_language = "en_US"
            
            # For hello_world template, no parameters needed
            result = await self.azure_service.send_template_message(
                to_phone=to_phone,
                template_name=template_name,
                template_language=template_language
            )
            
            logger.info(f"📱 Template message sent to {to_phone}: {result}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to send template message: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def send_custom_follow_up_template(self, to_phone: str, lead_name: str, business_name: str, offer_details: str) -> Dict[str, Any]:
        """Send custom follow-up template (requires approved template)"""
        
        try:
            # Custom template - you need to create and get this approved in Meta Business Manager
            template_name = "follow_up_call"  # You need to create this template
            template_language = "en_US"
            
            # Template parameters (if your template uses variables)
            template_params = [lead_name, business_name, offer_details]
            
            result = await self.azure_service.send_template_message(
                to_phone=to_phone,
                template_name=template_name,
                template_language=template_language,
                template_params=template_params
            )
            
            logger.info(f"📱 Custom template message sent to {to_phone}: {result}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to send custom template message: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def get_template_examples(self) -> List[Dict[str, Any]]:
        """Get examples of templates you should create in Meta Business Manager"""
        
        templates = [
            {
                "name": "follow_up_call",
                "category": "MARKETING",
                "language": "en_US",
                "content": """Hello {{1}}!

{{2}} called about {{3}} but you were unavailable.

Are you interested?
• Reply CALL ME for instant callback
• Reply YES for more details
• Reply STOP to unsubscribe

Thanks!
{{2}}""",
                "parameters": ["Lead Name", "Business Name", "Offer Details"]
            },
            {
                "name": "follow_up_hindi",
                "category": "MARKETING", 
                "language": "hi",
                "content": """नमस्ते {{1}}!

{{2}} की तरफ से {{3}} के बारे में कॉल किया था, लेकिन आप उपलब्ध नहीं थे।

क्या आप रुचि रखते हैं?
• हाँ - तुरंत कॉल बैक के लिए "CALL ME" भेजें
• जानकारी - अधिक विवरण के लिए "YES" भेजें
• रुकें - "STOP" भेजें

धन्यवाद!
{{2}}""",
                "parameters": ["Lead Name", "Business Name", "Offer Details"]
            },
            {
                "name": "course_reminder",
                "category": "MARKETING",
                "language": "en_US", 
                "content": """Hi {{1}}!

Don't miss out on {{2}}'s {{3}} course!

Limited seats available.
Call now: {{4}}

Best regards,
{{2}}""",
                "parameters": ["Lead Name", "Business Name", "Course Name", "Phone Number"]
            }
        ]
        
        return templates

# Global instance
azure_whatsapp_template_service = AzureWhatsAppTemplateService()