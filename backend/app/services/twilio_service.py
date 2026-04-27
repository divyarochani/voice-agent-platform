from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather
from app.core.config import settings
from datetime import datetime
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class TwilioService:
    def __init__(self):
        try:
            self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            self.phone_number = settings.TWILIO_PHONE_NUMBER
            # WhatsApp removed - using Azure Communication Services instead
            self.app_url = settings.APP_URL
            self.available = True
        except Exception as e:
            print(f"DEBUG - Twilio initialization failed: {str(e)}")
            self.client = None
            self.available = False
    
    async def make_call(self, to_phone: str, agent_id: str, lead_id: str) -> Dict[str, Any]:
        """Make a call using Twilio - integrated with live call queue"""
        
        if not self.available:
            return {"success": False, "error": "Twilio not available"}
        
        try:
            # Format phone number
            if not to_phone.startswith('+'):
                to_phone = f'+{to_phone}'
            
            logger.info(f"📞 Making call to {to_phone} for lead {lead_id}")
            
            # Make the call with live queue webhook
            call = self.client.calls.create(
                to=to_phone,
                from_=self.phone_number,
                url=f"{self.app_url}/api/twilio/voice?agent_id={agent_id}&lead_id={lead_id}",
                status_callback=f"{self.app_url}/api/live-calls/webhook/twilio-status?agent_id={agent_id}&lead_id={lead_id}",
                status_callback_method="POST",
                status_callback_event=["initiated", "ringing", "answered", "completed", "failed", "no-answer", "busy"],
                timeout=30,
                machine_detection="Enable",
                machine_detection_timeout=10
            )
            
            logger.info(f"✅ Call initiated: {call.sid}")
            
            # Register call with live queue service
            try:
                from app.services.live_call_queue_service import live_call_queue_service
                from app.core.database import async_db
                from bson import ObjectId
                
                # Get lead info from database
                if async_db is not None:
                    lead = await async_db.leads.find_one({"_id": ObjectId(lead_id)})
                    if lead:
                        # Update lead with called_at timestamp immediately when call is initiated
                        await async_db.leads.update_one(
                            {"_id": ObjectId(lead_id)},
                            {"$set": {"called_at": datetime.utcnow(), "twilio_call_sid": call.sid}}
                        )
                        logger.info(f"✅ Set called_at timestamp for lead {lead_id}")
                        
                        # Register the call in live queue
                        call_info = {
                            "call_id": call.sid,
                            "call_sid": call.sid,
                            "lead_id": lead_id,
                            "name": lead.get("name", "Unknown"),
                            "phone": to_phone,
                            "agent_id": agent_id,
                            "status": "initiated",
                            "call_started_at": None,  # Will be set when answered
                            "outcome": None
                        }
                        
                        live_call_queue_service.active_calls[call.sid] = call_info
                        logger.info(f"✅ Call registered in live queue: {call.sid}")
                    else:
                        logger.warning(f"⚠️ Lead not found: {lead_id}")
                else:
                    logger.warning("⚠️ Database not available for call registration")
                    
            except Exception as reg_error:
                logger.error(f"❌ Failed to register call in live queue: {str(reg_error)}")
            
            return {
                "success": True,
                "call_sid": call.sid,
                "message": "Call initiated successfully"
            }
            
        except Exception as e:
            logger.error(f"❌ Error making call: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    async def make_callback_call(self, phone: str, agent_id: str, lead_id: str, priority: str = "normal") -> Dict[str, Any]:
        """Make immediate callback call to lead who requested it via WhatsApp"""
        
        if not self.available:
            return {"status": "error", "message": "Twilio not available", "call_sid": None}
        
        try:
            print(f"DEBUG - Making callback call to {phone} for lead {lead_id}")
            
            # Make the call with callback-specific webhook
            call = self.client.calls.create(
                to=phone,
                from_=self.phone_number,
                url=f"{self.app_url}/api/twilio/voice?agent_id={agent_id}&lead_id={lead_id}&callback=true",
                status_callback=f"{self.app_url}/api/twilio/status?agent_id={agent_id}&lead_id={lead_id}&callback=true",
                status_callback_method="POST",
                status_callback_event=["initiated", "ringing", "answered", "completed", "failed", "no-answer", "busy"],
                timeout=30,
                machine_detection="Enable",
                machine_detection_timeout=10
            )
            
            print(f"DEBUG - Callback call initiated: {call.sid}")
            
            return {
                "status": "success",
                "message": "Callback call initiated",
                "call_sid": call.sid,
                "priority": priority,
                "initiated_at": datetime.utcnow()
            }
            
        except Exception as e:
            print(f"DEBUG - Error making callback call: {str(e)}")
            return {
                "status": "error", 
                "message": str(e),
                "call_sid": None
            }
    
    def make_call_sync(self, to: str, agent_id: str, lead_id: str) -> str:
        """Initiate outbound call via Twilio (synchronous version). Returns call SID."""
        if not self.available:
            return "twilio_unavailable"
            
        call = self.client.calls.create(
            to=to,
            from_=self.phone_number,
            url=f"{self.app_url}/api/twilio/voice?agent_id={agent_id}&lead_id={lead_id}",
            status_callback=f"{self.app_url}/api/live-calls/webhook/twilio-status?agent_id={agent_id}&lead_id={lead_id}",
            status_callback_method="POST",
            status_callback_event=["initiated", "ringing", "answered", "completed", "failed", "no-answer", "busy"],
            timeout=30,
            machine_detection="Enable",
        )
        
        # Register call with live queue service (synchronous)
        try:
            from app.services.live_call_queue_service import live_call_queue_service
            from app.core.database import get_sync_db
            from bson import ObjectId
            
            # Get lead info from database
            db = get_sync_db()
            if db is not None:
                lead = db.leads.find_one({"_id": ObjectId(lead_id)})
                if lead:
                    # Register the call in live queue
                    call_info = {
                        "call_id": call.sid,
                        "call_sid": call.sid,
                        "lead_id": lead_id,
                        "name": lead.get("name", "Unknown"),
                        "phone": to,
                        "agent_id": agent_id,
                        "status": "initiated",
                        "call_started_at": None,
                        "outcome": None
                    }
                    
                    live_call_queue_service.active_calls[call.sid] = call_info
                    logger.info(f"✅ Call registered in live queue (sync): {call.sid}")
                else:
                    logger.warning(f"⚠️ Lead not found: {lead_id}")
            else:
                logger.warning("⚠️ Database not available for call registration")
                
        except Exception as reg_error:
            logger.error(f"❌ Failed to register call in live queue (sync): {str(reg_error)}")
        
        return call.sid

    def make_realtime_call(self, to: str, agent_id: str, lead_id: str) -> str:
        """Initiate outbound call via Twilio using GPT Realtime Mini. Returns call SID."""
        if not self.available:
            return "twilio_unavailable"
            
        call = self.client.calls.create(
            to=to,
            from_=self.phone_number,
            url=f"{self.app_url}/api/twilio/voice-realtime?agent_id={agent_id}&lead_id={lead_id}",
            status_callback=f"{self.app_url}/api/live-calls/webhook/twilio-status?agent_id={agent_id}&lead_id={lead_id}",
            status_callback_method="POST",
            status_callback_event=["initiated", "ringing", "answered", "completed", "failed", "no-answer", "busy"],
            timeout=60,  # Increased timeout to 60 seconds
            machine_detection="Enable",
            machine_detection_timeout=15,  # Longer machine detection timeout
            record=False  # Disable recording for better performance
        )
        
        # Register call with live queue service (synchronous)
        try:
            from app.services.live_call_queue_service import live_call_queue_service
            from app.core.database import get_sync_db
            from bson import ObjectId
            
            # Get lead info from database
            db = get_sync_db()
            if db is not None:
                lead = db.leads.find_one({"_id": ObjectId(lead_id)})
                if lead:
                    # Register the call in live queue
                    call_info = {
                        "call_id": call.sid,
                        "call_sid": call.sid,
                        "lead_id": lead_id,
                        "name": lead.get("name", "Unknown"),
                        "phone": to,
                        "agent_id": agent_id,
                        "status": "initiated",
                        "call_started_at": None,
                        "outcome": None
                    }
                    
                    live_call_queue_service.active_calls[call.sid] = call_info
                    logger.info(f"✅ Realtime call registered in live queue: {call.sid}")
                else:
                    logger.warning(f"⚠️ Lead not found: {lead_id}")
            else:
                logger.warning("⚠️ Database not available for call registration")
                
        except Exception as reg_error:
            logger.error(f"❌ Failed to register realtime call in live queue: {str(reg_error)}")
        
        return call.sid

    def send_whatsapp(self, to: str, message: str) -> str:
        """Send WhatsApp message via Twilio."""
        if not self.available:
            return "twilio_unavailable"
            
        msg = self.client.messages.create(
            body=message,
            from_=self.whatsapp_number,
            to=f"whatsapp:{to}",
        )
        return msg.sid

    def build_twiml_intro(self, tts_url: str) -> str:
        """Build TwiML for call intro."""
        resp = VoiceResponse()
        resp.play(tts_url)
        gather = Gather(input="speech", timeout=5, speech_timeout="auto",
                        action=f"{self.app_url}/api/twilio/gather", method="POST")
        resp.append(gather)
        return str(resp)

# Global instance
twilio_service = TwilioService()

# Legacy functions for backward compatibility
async def make_call(to: str, agent_id: str, lead_id: str) -> str:
    result = await twilio_service.make_call(to, agent_id, lead_id)
    return result.get("call_sid", "error")

def make_call_sync(to: str, agent_id: str, lead_id: str) -> str:
    return twilio_service.make_call_sync(to, agent_id, lead_id)

def make_realtime_call(to: str, agent_id: str, lead_id: str) -> str:
    return twilio_service.make_realtime_call(to, agent_id, lead_id)

def send_whatsapp(to: str, message: str) -> str:
    return twilio_service.send_whatsapp(to, message)

def build_twiml_intro(tts_url: str) -> str:
    return twilio_service.build_twiml_intro(tts_url)
