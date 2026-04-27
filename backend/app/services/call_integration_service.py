"""
Call Integration Service - Bridge between existing call system and live queue
"""
from app.services.live_call_queue_service import live_call_queue_service, CallStatus
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class CallIntegrationService:
    """Service to integrate existing call system with live queue"""
    
    @staticmethod
    async def add_call_to_live_queue(lead_id: str, agent_id: str, user_id: str, lead_data: dict, call_sid: str = None):
        """Add a call to live queue when it starts"""
        try:
            call_id = f"integrated_call_{lead_id}_{int(datetime.utcnow().timestamp())}"
            
            call_info = {
                "call_id": call_id,
                "lead_id": lead_id,
                "name": lead_data.get("name", "Unknown"),
                "phone": lead_data.get("phone", ""),
                "status": CallStatus.CALLING,
                "call_started_at": datetime.utcnow(),
                "agent_id": agent_id,
                "user_id": user_id
            }
            
            if call_sid:
                call_info["twilio_call_sid"] = call_sid
                call_info["status"] = CallStatus.RINGING
            
            # Add to live queue
            live_call_queue_service.active_calls[call_id] = call_info
            
            # Emit update
            await live_call_queue_service._emit_call_status_update(
                call_id, 
                call_info["status"]
            )
            
            logger.info(f"✅ Added call to live queue: {call_id}")
            return call_id
            
        except Exception as e:
            logger.error(f"❌ Error adding call to live queue: {e}")
            return None
    
    @staticmethod
    async def update_call_in_live_queue(call_sid: str, status: str, additional_data: dict = None):
        """Update call status in live queue"""
        try:
            # Find call by Twilio SID
            call_id = None
            for cid, call_info in live_call_queue_service.active_calls.items():
                if call_info.get("twilio_call_sid") == call_sid:
                    call_id = cid
                    break
            
            if call_id:
                await live_call_queue_service.update_call_status(
                    call_sid=call_sid,
                    status=status,
                    additional_data=additional_data or {}
                )
                logger.info(f"✅ Updated call in live queue: {call_id} -> {status}")
            else:
                logger.warning(f"⚠️ Call not found in live queue for SID: {call_sid}")
                
        except Exception as e:
            logger.error(f"❌ Error updating call in live queue: {e}")
    
    @staticmethod
    async def sync_existing_calling_leads(db):
        """Sync leads that are currently in 'calling' status"""
        try:
            # Find leads currently being called
            calling_leads = await db.leads.find({"status": "calling"}).to_list(None)
            
            synced_count = 0
            for lead in calling_leads:
                lead_id = str(lead["_id"])
                
                # Skip if already in live queue
                if live_call_queue_service._is_lead_in_queue_or_calling(lead_id):
                    continue
                
                # Add to live queue
                call_id = await CallIntegrationService.add_call_to_live_queue(
                    lead_id=lead_id,
                    agent_id=lead.get("agent_id", "unknown"),
                    user_id=lead.get("user_id", "unknown"),
                    lead_data=lead
                )
                
                if call_id:
                    synced_count += 1
            
            logger.info(f"✅ Synced {synced_count} existing calling leads to live queue")
            return synced_count
            
        except Exception as e:
            logger.error(f"❌ Error syncing existing calls: {e}")
            return 0

# Global instance
call_integration_service = CallIntegrationService()