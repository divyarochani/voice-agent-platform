"""
Live Calls API - Real-time call queue and status management
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.auth import get_current_user
from app.core.database import get_db
from app.services.live_call_queue_service import live_call_queue_service, CallOutcome, CallStatus
from typing import List, Dict, Any
from pydantic import BaseModel
from datetime import datetime
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/live-calls", tags=["live-calls"])

class StartCallsRequest(BaseModel):
    lead_ids: List[str]
    agent_id: str

class UpdateOutcomeRequest(BaseModel):
    call_id: str
    outcome: CallOutcome
    notes: str = ""

@router.post("/start-queue")
async def start_call_queue(
    request: StartCallsRequest,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Start calling a batch of leads"""
    try:
        result = await live_call_queue_service.add_leads_to_queue(
            lead_ids=request.lead_ids,
            agent_id=request.agent_id,
            user_id=str(current_user["_id"]),
            db=db
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Error starting call queue: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/queue-status")
async def get_queue_status():
    """Get current queue and active calls status (public for demo)"""
    try:
        status = live_call_queue_service.get_queue_status()
        return status
        
    except Exception as e:
        logger.error(f"❌ Error getting queue status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/queue")
async def get_queue():
    """Alias for /queue-status for backward compatibility"""
    try:
        status = live_call_queue_service.get_queue_status()
        return status
        
    except Exception as e:
        logger.error(f"❌ Error getting queue: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/update-outcome")
async def update_call_outcome(
    request: UpdateOutcomeRequest,
    current_user=Depends(get_current_user)
):
    """Update call outcome after conversation"""
    try:
        await live_call_queue_service.update_call_outcome(
            call_id=request.call_id,
            outcome=request.outcome,
            notes=request.notes
        )
        
        return {"success": True, "message": "Call outcome updated"}
        
    except Exception as e:
        logger.error(f"❌ Error updating call outcome: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/webhook/twilio-status")
async def twilio_call_status_webhook(request: Request):
    """Webhook to receive call status updates from Twilio"""
    try:
        # Parse Twilio webhook data
        form_data = await request.form()
        
        call_sid = form_data.get("CallSid")
        call_status = form_data.get("CallStatus")
        call_duration = form_data.get("CallDuration", "0")
        
        logger.info(f"📞 Twilio webhook: {call_sid} -> {call_status}")
        
        # Update call status
        additional_data = {
            "duration": int(call_duration) if call_duration.isdigit() else 0
        }
        
        await live_call_queue_service.update_call_status(
            call_sid=call_sid,
            status=call_status,
            additional_data=additional_data
        )
        
        # Clear call data cache and flush conversation state when call completes (prevents memory leaks)
        if call_status in ["completed", "failed", "no-answer", "busy", "canceled"]:
            try:
                from app.services.twilio_realtime_service import clear_call_cache, flush_conversation_state_to_db, clear_conversation_state
                
                # Flush conversation state to DB asynchronously
                # Extract agent_id and lead_id from form data or lookup from active calls
                agent_id = form_data.get("agent_id", "")
                lead_id = form_data.get("lead_id", "")
                
                # If not in form data, try to get from live queue
                if not agent_id or not lead_id:
                    for call_id, call_info in live_call_queue_service.active_calls.items():
                        if call_info.get("twilio_call_sid") == call_sid or call_info.get("call_sid") == call_sid:
                            agent_id = call_info.get("agent_id", "")
                            lead_id = call_info.get("lead_id", "")
                            break
                
                # Flush conversation state to DB (async, non-blocking)
                if agent_id and lead_id:
                    await flush_conversation_state_to_db(call_sid, agent_id, lead_id)
                    logger.info(f"💾 Flushed conversation state to DB for call {call_sid}")
                else:
                    # If we can't find agent/lead, just clear from memory
                    clear_conversation_state(call_sid)
                    logger.warning(f"⚠️ Could not find agent/lead for call {call_sid}, cleared from memory only")
                
                # Clear call data cache
                clear_call_cache(call_sid)
                logger.info(f"🗑️ Cleared cache for completed call {call_sid}")
            except Exception as cache_error:
                logger.warning(f"⚠️ Failed to clear call cache/state: {cache_error}")
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"❌ Error in Twilio webhook: {str(e)}")
        return {"status": "error", "message": str(e)}

@router.post("/demo/populate-test-data")
async def populate_demo_data():
    """DISABLED - Use sync-existing-calls instead to see real leads"""
    return {
        "success": False,
        "message": "Demo data disabled. Use 'Sync Existing Calls' button to see your real leads from database."
    }

@router.post("/pause-queue")
async def pause_call_queue(current_user=Depends(get_current_user)):
    """Pause the call queue"""
    try:
        await live_call_queue_service.pause_queue()
        return {"success": True, "message": "Call queue paused"}
        
    except Exception as e:
        logger.error(f"❌ Error pausing queue: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/resume-queue")
async def resume_call_queue(current_user=Depends(get_current_user)):
    """Resume the call queue"""
    try:
        await live_call_queue_service.resume_queue()
        return {"success": True, "message": "Call queue resumed"}
        
    except Exception as e:
        logger.error(f"❌ Error resuming queue: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/active-calls")
async def get_active_calls():
    """Get all currently active calls (public for demo)"""
    try:
        status = live_call_queue_service.get_queue_status()
        return {
            "active_calls": status["active_calls"],
            "count": status["active_calls_count"]
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting active calls: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sync-existing-calls")
async def sync_existing_calls(
    db=Depends(get_db)
):
    """Sync existing calls with live queue system - shows REAL leads from database (no auth for testing)"""
    try:
        # Clear all data first
        live_call_queue_service.active_calls.clear()
        live_call_queue_service.call_queue.clear()
        
        logger.info("🔄 Cleared all data, syncing only ACTIVE calls from database...")
        
        # Get ONLY leads that are currently being called (status = "calling")
        calling_leads = await db.leads.find({
            "status": "calling"
        }).to_list(None)
        
        logger.info(f"📞 Found {len(calling_leads)} leads with status 'calling'")
        
        # Add them to active calls
        for lead in calling_leads:
            # ✅ BUG FIX 4: Use twilio_call_sid if available, otherwise create sync ID
            twilio_call_sid = lead.get("twilio_call_sid", "")
            if twilio_call_sid:
                call_id = twilio_call_sid  # Use actual Twilio SID as key
            else:
                call_id = f"sync_call_{str(lead['_id'])}_{int(datetime.utcnow().timestamp())}"
            
            # Get agent info
            agent = await db.agents.find_one({"agent_id": lead.get("agent_id")})
            agent_name = agent.get("campaign_name", "Unknown Agent") if agent else "Unknown Agent"
            
            call_info = {
                "call_id": call_id,
                "call_sid": twilio_call_sid if twilio_call_sid else call_id,  # Add call_sid
                "twilio_call_sid": twilio_call_sid if twilio_call_sid else call_id,  # ✅ Add this!
                "lead_id": str(lead["_id"]),
                "name": lead.get("name", "Unknown"),
                "phone": lead.get("phone", ""),
                "status": CallStatus.CALLING,
                "call_started_at": lead.get("called_at", datetime.utcnow()),
                "agent_id": lead.get("agent_id", "unknown"),
                "agent_name": agent_name,
                "user_id": str(lead.get("user_id", ""))
            }
            
            live_call_queue_service.active_calls[call_id] = call_info
            logger.info(f"✅ Added to live queue: {lead.get('name')} ({lead.get('phone')}) [SID: {twilio_call_sid or 'sync'}]")
        
        # DON'T add queued leads - only show what's actively calling
        # Queue will be empty unless calls are actively being processed by Celery
        
        # Emit updates to frontend
        await live_call_queue_service._emit_queue_update()
        
        logger.info(f"🎉 Sync complete: {len(calling_leads)} active calls, 0 in queue (queue only shows during active campaign)")
        
        return {
            "success": True,
            "synced_active_calls": len(calling_leads),
            "synced_queued_leads": 0,
            "message": f"Synced {len(calling_leads)} active calls. Queue will populate when campaign is running.",
            "active_calls": list(live_call_queue_service.active_calls.values()),
            "queue": live_call_queue_service.call_queue
        }
        
    except Exception as e:
        logger.error(f"❌ Error syncing existing calls: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/simulate-test-calls")
async def simulate_test_calls(current_user=Depends(get_current_user)):
    """Simulate some test calls for demo purposes"""
    try:
        from datetime import datetime
        
        # Create some test call data
        test_calls = [
            {
                "call_id": f"test_call_1_{int(datetime.utcnow().timestamp())}",
                "lead_id": "test_lead_1",
                "name": "Test Lead 1",
                "phone": "+919999999991",
                "status": CallStatus.CALLING,
                "call_started_at": datetime.utcnow(),
                "agent_id": "test_agent",
                "user_id": str(current_user["_id"])
            },
            {
                "call_id": f"test_call_2_{int(datetime.utcnow().timestamp())}",
                "lead_id": "test_lead_2", 
                "name": "Test Lead 2",
                "phone": "+919999999992",
                "status": CallStatus.RINGING,
                "call_started_at": datetime.utcnow(),
                "agent_id": "test_agent",
                "user_id": str(current_user["_id"])
            }
        ]
        
        # Add to live queue
        for call_info in test_calls:
            live_call_queue_service.active_calls[call_info["call_id"]] = call_info
        
        # Add some queue items
        queue_items = [
            {
                "lead_id": "queue_lead_1",
                "name": "Queue Lead 1", 
                "phone": "+919999999993",
                "agent_id": "test_agent",
                "user_id": str(current_user["_id"]),
                "status": CallStatus.QUEUED,
                "queued_at": datetime.utcnow(),
                "priority": "normal"
            },
            {
                "lead_id": "queue_lead_2",
                "name": "Queue Lead 2",
                "phone": "+919999999994", 
                "agent_id": "test_agent",
                "user_id": str(current_user["_id"]),
                "status": CallStatus.QUEUED,
                "queued_at": datetime.utcnow(),
                "priority": "high"
            }
        ]
        
        live_call_queue_service.call_queue.extend(queue_items)
        
        # Emit updates
        await live_call_queue_service._emit_queue_update()
        
        return {
            "success": True,
            "message": "Test calls and queue items created",
            "active_calls": len(test_calls),
            "queued_calls": len(queue_items)
        }
        
    except Exception as e:
        logger.error(f"❌ Error simulating test calls: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/trigger-test-call")
async def trigger_test_call(current_user=Depends(get_current_user), db=Depends(get_db)):
    """Trigger a test call through the live queue system"""
    try:
        # Get a lead to call
        lead = await db.leads.find_one({
            "user_id": str(current_user["_id"]),
            "status": {"$ne": "calling"}
        })
        
        if not lead:
            return {"success": False, "message": "No available leads to call"}
        
        # Get an agent
        agent = await db.agents.find_one({"user_id": str(current_user["_id"])})
        if not agent:
            return {"success": False, "message": "No agent found"}
        
        # Add to live queue
        result = await live_call_queue_service.add_leads_to_queue(
            lead_ids=[str(lead["_id"])],
            agent_id=agent.get("agent_id", "unknown"),
            user_id=str(current_user["_id"]),
            db=db  # Pass the database instance
        )
        
        return {
            "success": True,
            "message": f"Test call triggered for {lead.get('name', 'Unknown')}",
            "result": result
        }
        
    except Exception as e:
        logger.error(f"❌ Error triggering test call: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
@router.get("/leads-for-testing")
async def get_leads_for_testing(agent_id: str = None):
    """Get leads for live call testing (public endpoint) - optionally filter by agent"""
    try:
        from app.core.database import get_sync_db
        
        db = get_sync_db()
        if db is None:
            return {"leads": [], "total_count": 0, "agent_id": agent_id}
        
        # Build query filter
        query_filter = {}
        if agent_id:
            query_filter["agent_id"] = agent_id
        
        # Get leads (filtered by agent if specified)
        leads = list(db.leads.find(query_filter).limit(50))
        
        # Format leads for frontend
        formatted_leads = []
        for lead in leads:
            formatted_leads.append({
                "_id": str(lead["_id"]),
                "name": lead.get("name", "Unknown"),
                "phone": lead.get("phone", "no phone"),
                "status": lead.get("status", "unknown"),
                "agent_id": lead.get("agent_id", "no agent")
            })
        
        return {
            "leads": formatted_leads,
            "total_count": len(formatted_leads),
            "agent_id": agent_id,
            "filtered": bool(agent_id)
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting leads for testing: {str(e)}")
        return {"leads": [], "total_count": 0, "agent_id": agent_id}

@router.get("/agents-for-testing")
async def get_agents_for_testing():
    """Get agents for live call testing (public endpoint)"""
    try:
        from app.core.database import get_sync_db
        
        db = get_sync_db()
        if db is None:
            return {"agents": []}
        
        # Get all agents (for testing - no user filter)
        agents = list(db.agents.find({"status": {"$in": ["running", "ready"]}}).limit(20))
        
        # Format agents for frontend
        formatted_agents = []
        for agent in agents:
            # Use campaign_name as the display name since name field is missing
            display_name = agent.get("campaign_name", "Unknown Campaign")
            if not display_name or display_name.strip() == "":
                display_name = f"Agent {agent.get('agent_id', 'Unknown')}"
            
            formatted_agents.append({
                "agent_id": agent.get("agent_id", "unknown"),
                "name": display_name,  # Use campaign_name as name
                "campaign_name": agent.get("campaign_name", "Unknown Campaign"),
                "status": agent.get("status", "unknown")
            })
        
        return {"agents": formatted_agents}
        
    except Exception as e:
        logger.error(f"❌ Error getting agents for testing: {str(e)}")
        return {"agents": []}

@router.get("/outcome-stats")
async def get_outcome_stats():
    """Get real-time call outcome statistics"""
    try:
        stats = live_call_queue_service.get_call_outcome_stats()
        
        # Add some additional metrics
        total_calls = sum(stats.values())
        success_rate = 0
        if total_calls > 0:
            interested_count = stats.get('interested', 0)
            callback_count = stats.get('callback_requested', 0)
            success_rate = ((interested_count + callback_count) / total_calls) * 100
        
        return {
            "outcome_stats": stats,
            "total_calls": total_calls,
            "success_rate": round(success_rate, 1),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting outcome stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agent-by-id/{agent_mongo_id}")
async def get_agent_by_mongo_id(agent_mongo_id: str):
    """Get agent by MongoDB ObjectId for live call testing (public endpoint)"""
    try:
        from app.core.database import get_sync_db
        from bson import ObjectId
        
        db = get_sync_db()
        if db is None:
            return {"agent": None}
        
        # Get agent by MongoDB ObjectId
        agent = db.agents.find_one({"_id": ObjectId(agent_mongo_id)})
        
        if agent:
            # Format agent for frontend
            display_name = agent.get("campaign_name", "Unknown Campaign")
            if not display_name or display_name.strip() == "":
                display_name = f"Agent {agent.get('agent_id', 'Unknown')}"
            
            formatted_agent = {
                "agent_id": agent.get("agent_id", "unknown"),
                "name": display_name,
                "campaign_name": agent.get("campaign_name", "Unknown Campaign"),
                "status": agent.get("status", "unknown"),
                "mongo_id": str(agent["_id"])
            }
            
            return {"agent": formatted_agent}
        else:
            return {"agent": None}
        
    except Exception as e:
        logger.error(f"❌ Error getting agent by MongoDB ID: {str(e)}")
        return {"agent": None}

@router.get("/usage-stats")
async def get_usage_stats():
    """Get current audio token usage stats (public for demo)"""
    try:
        from app.services.unified_realtime_service import unified_service
        
        usage_stats = unified_service.get_usage_stats()
        
        # Calculate totals
        total_audio_tokens = usage_stats.get('input_audio_tokens', 0) + usage_stats.get('output_audio_tokens', 0)
        
        # Rough cost estimation (approximate rates)
        input_audio_cost = (usage_stats.get('input_audio_tokens', 0) / 1000) * 0.06
        output_audio_cost = (usage_stats.get('output_audio_tokens', 0) / 1000) * 0.24
        total_audio_cost = input_audio_cost + output_audio_cost
        
        return {
            "current_session_usage": usage_stats,
            "audio_summary": {
                "total_audio_tokens": total_audio_tokens,
                "input_audio_tokens": usage_stats.get('input_audio_tokens', 0),
                "output_audio_tokens": usage_stats.get('output_audio_tokens', 0)
            },
            "estimated_costs": {
                "input_audio_cost": round(input_audio_cost, 4),
                "output_audio_cost": round(output_audio_cost, 4),
                "total_audio_cost": round(total_audio_cost, 4),
                "currency": "USD"
            },
            "note": "These are current session stats only. For complete usage, check Azure Portal → OpenAI → Metrics"
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting usage stats: {str(e)}")
        return {
            "error": str(e),
            "message": "No usage data available - might mean no calls have been made yet"
        }

@router.post("/test-socket-emit")
async def test_socket_emit():
    """Test Socket.IO emit functionality"""
    try:
        from app.websocket.call_events import sio
        from datetime import datetime
        
        # Emit a test event
        test_data = {
            "message": "Test Socket.IO event",
            "timestamp": datetime.utcnow().isoformat(),
            "test": True
        }
        
        await sio.emit("test_event", test_data)
        logger.info(f"✅ Test Socket.IO event emitted: {test_data}")
        
        # Also emit a queue update
        await live_call_queue_service._emit_queue_update()
        logger.info("✅ Queue update emitted")
        
        return {
            "success": True,
            "message": "Socket.IO test events emitted",
            "data": test_data,
            "active_calls_count": len(live_call_queue_service.active_calls),
            "queue_length": len(live_call_queue_service.call_queue)
        }
        
    except Exception as e:
        logger.error(f"❌ Error testing Socket.IO: {str(e)}")
        return {"success": False, "error": str(e)}