from app.tasks.scrape_tasks import celery_app
from app.core.database import get_sync_db
from app.services.twilio_service import make_call, send_whatsapp
from app.services.live_call_queue_service import live_call_queue_service, CallStatus
from bson import ObjectId
from datetime import datetime
import time
import asyncio

@celery_app.task(bind=True, max_retries=3, ignore_result=True)
def process_call_queue(self, lead_id: str, agent_id: str, user_id: str):
    """Process a single call from the queue using Twilio."""
    print(f"DEBUG - Processing Twilio call: lead_id={lead_id}, agent_id={agent_id}, user_id={user_id}")
    
    db = get_sync_db()
    if db is None:
        print("ERROR - Could not connect to database")
        return None
    
    try:
        lead = db.leads.find_one({"_id": ObjectId(lead_id)})
        agent = db.agents.find_one({"agent_id": agent_id})
        
        print(f"DEBUG - Found lead: {lead is not None}, Found agent: {agent is not None}")
        
        if not lead or not agent:
            print("ERROR - Lead or agent not found")
            return None

        # Mark as calling
        db.leads.update_one({"_id": ObjectId(lead_id)}, {"$set": {"status": "calling"}})
        print(f"DEBUG - Marked lead {lead_id} as calling")

        # ✅ Add to live queue system
        call_id = f"celery_call_{lead_id}_{int(datetime.utcnow().timestamp())}"
        call_info = {
            "call_id": call_id,
            "lead_id": lead_id,
            "name": lead.get("name", "Unknown"),
            "phone": lead.get("phone", ""),
            "status": CallStatus.CALLING,
            "call_started_at": datetime.utcnow(),
            "agent_id": agent_id,
            "user_id": user_id
        }
        
        # Add to live queue active calls
        live_call_queue_service.active_calls[call_id] = call_info
        print(f"DEBUG - Added to live queue: {call_id}")
        
        # Emit live update (async call in sync context)
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(live_call_queue_service._emit_call_status_update(call_id, CallStatus.CALLING))
            loop.close()
        except Exception as e:
            print(f"DEBUG - Could not emit live update: {e}")

        # Make actual Twilio call using Realtime API
        print(f"DEBUG - Making Twilio call with Realtime API to {lead['phone']} for agent {agent_id}")
        
        try:
            from app.services.twilio_service import make_realtime_call
            call_sid = make_realtime_call(lead["phone"], agent_id, lead_id)
            print(f"DEBUG - Twilio Realtime call initiated with SID: {call_sid}")
            
            # Log the call initiation
            db.call_logs.insert_one({
                "lead_id": lead_id, 
                "agent_id": agent_id, 
                "user_id": user_id,
                "twilio_call_sid": call_sid, 
                "direction": "outbound",
                "status": "initiated", 
                "realtime_api": True,  # Mark as using Realtime API
                "created_at": datetime.utcnow(),
            })
            
            # ✅ Update live queue with Twilio call SID
            if call_id in live_call_queue_service.active_calls:
                live_call_queue_service.active_calls[call_id]["twilio_call_sid"] = call_sid
                live_call_queue_service.active_calls[call_id]["status"] = CallStatus.RINGING
                
                # Emit ringing update
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(live_call_queue_service._emit_call_status_update(call_id, CallStatus.RINGING))
                    loop.close()
                except Exception as e:
                    print(f"DEBUG - Could not emit ringing update: {e}")
            
            print(f"DEBUG - Twilio Realtime call task completed successfully for lead {lead_id}")
            return None
            
        except Exception as twilio_error:
            print(f"ERROR - Twilio Realtime call failed: {str(twilio_error)}")
            # Mark as failed if Twilio call fails
            db.leads.update_one({"_id": ObjectId(lead_id)}, {"$set": {"status": "failed"}})
            return None

    except Exception as exc:
        print(f"ERROR - Call task failed: {str(exc)}")
        db.leads.update_one({"_id": ObjectId(lead_id)}, {"$set": {"status": "failed"}})
        raise self.retry(exc=exc, countdown=30)
