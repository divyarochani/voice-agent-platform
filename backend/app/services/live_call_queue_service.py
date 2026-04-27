"""
Live Call Queue Service - Real-time call management and status tracking
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import logging
import re
from app.core.database import get_db
from app.websocket.call_events import sio

logger = logging.getLogger(__name__)

class CallStatus(str, Enum):
    QUEUED = "queued"
    CALLING = "calling"
    RINGING = "ringing"
    ANSWERED = "answered"
    NO_ANSWER = "no_answer"
    BUSY = "busy"
    FAILED = "failed"
    COMPLETED = "completed"

class CallOutcome(str, Enum):
    INTERESTED = "interested"
    NOT_INTERESTED = "not_interested"
    CALLBACK_REQUESTED = "callback_requested"
    VOICEMAIL = "voicemail"
    WRONG_NUMBER = "wrong_number"
    NO_RESPONSE = "no_response"
    HUNG_UP = "hung_up"
    BUSY_SIGNAL = "busy_signal"

class LiveCallQueueService:
    def __init__(self):
        """Initialize Live Call Queue Service"""
        self.active_calls: Dict[str, Dict] = {}  # call_id -> call_info
        self.call_queue: List[Dict] = []  # Queue of leads to call
        self.max_concurrent_calls = 5  # Maximum parallel calls
        
        # Real-time conversation tracking
        self.call_transcripts: Dict[str, List[Dict]] = {}  # call_id -> transcript messages
        self.call_outcomes: Dict[str, Dict] = {}  # call_id -> outcome analysis
        
        logger.info("✅ Live Call Queue Service initialized with real-time outcome tracking")
    
    async def analyze_conversation_outcome(self, call_id: str, transcript_text: str, speaker: str = "user") -> Optional[CallOutcome]:
        """Analyze conversation in real-time to detect outcomes"""
        try:
            if call_id not in self.call_transcripts:
                self.call_transcripts[call_id] = []
            
            # Add to transcript
            self.call_transcripts[call_id].append({
                "timestamp": datetime.utcnow(),
                "speaker": speaker,
                "text": transcript_text.lower().strip()
            })
            
            # Analyze for outcomes (case-insensitive)
            text_lower = transcript_text.lower().strip()
            
            # 1. NOT INTERESTED patterns
            not_interested_patterns = [
                r'\b(not interested|nahi chahiye|nhi chahiye|no thanks|not now)\b',
                r'\b(busy|vyast|time nahi|samay nahi)\b',
                r'\b(don\'t want|nahi chaahiye|refuse|reject)\b',
                r'\b(already have|pehle se hai|mil gaya)\b',
                r'\b(not required|jarurat nahi|need nahi)\b'
            ]
            
            for pattern in not_interested_patterns:
                if re.search(pattern, text_lower):
                    outcome = CallOutcome.NOT_INTERESTED
                    await self._update_call_outcome_realtime(call_id, outcome, f"Customer said: {transcript_text}")
                    return outcome
            
            # 2. CALLBACK REQUESTED patterns
            callback_patterns = [
                r'\b(call back|callback|wapas call|phir call)\b',
                r'\b(call later|baad mein call|later call)\b',
                r'\b(busy now|abhi busy|samay nahi|time nahi)\b',
                r'\b(call tomorrow|kal call|next time)\b'
            ]
            
            for pattern in callback_patterns:
                if re.search(pattern, text_lower):
                    outcome = CallOutcome.CALLBACK_REQUESTED
                    await self._update_call_outcome_realtime(call_id, outcome, f"Customer requested callback: {transcript_text}")
                    return outcome
            
            # 3. INTERESTED patterns
            interested_patterns = [
                r'\b(interested|yes|haan|ha|sure|okay|ok|accha)\b',
                r'\b(tell me more|aur batao|detail|information)\b',
                r'\b(sounds good|good|nice|achha|theek)\b',
                r'\b(when|kab|how|kaise|price|kitna|cost)\b'
            ]
            
            for pattern in interested_patterns:
                if re.search(pattern, text_lower):
                    outcome = CallOutcome.INTERESTED
                    await self._update_call_outcome_realtime(call_id, outcome, f"Customer showed interest: {transcript_text}")
                    return outcome
            
            # 4. WRONG NUMBER patterns
            wrong_number_patterns = [
                r'\b(wrong number|galat number|kaun bol raha|who is this)\b',
                r'\b(don\'t know|nahi jaanta|pata nahi|malum nahi)\b'
            ]
            
            for pattern in wrong_number_patterns:
                if re.search(pattern, text_lower):
                    outcome = CallOutcome.WRONG_NUMBER
                    await self._update_call_outcome_realtime(call_id, outcome, f"Wrong number: {transcript_text}")
                    return outcome
            
            # 5. Check for abrupt hang-up (very short responses)
            if len(text_lower) < 10 and any(word in text_lower for word in ['bye', 'hello', 'kaun', 'who']):
                # Might be about to hang up, but don't mark as hung up yet
                pass
            
            return None  # No clear outcome detected yet
            
        except Exception as e:
            logger.error(f"❌ Error analyzing conversation outcome: {str(e)}")
            return None
    
    async def handle_call_hang_up(self, call_id: str, duration: int = 0):
        """Handle when a call is hung up - analyze if it was abrupt"""
        try:
            if call_id not in self.active_calls:
                return
            
            call_info = self.active_calls[call_id]
            call_start = call_info.get("call_started_at")
            
            if call_start:
                actual_duration = (datetime.utcnow() - call_start).total_seconds()
            else:
                actual_duration = duration
            
            # If call was very short (less than 10 seconds), likely hung up
            if actual_duration < 10:
                outcome = CallOutcome.HUNG_UP
                await self._update_call_outcome_realtime(call_id, outcome, f"Call hung up after {actual_duration:.1f} seconds")
            
            # If no outcome was detected during conversation, mark as no response
            elif call_id not in self.call_outcomes:
                outcome = CallOutcome.NO_RESPONSE
                await self._update_call_outcome_realtime(call_id, outcome, "No clear response from customer")
            
        except Exception as e:
            logger.error(f"❌ Error handling call hang up: {str(e)}")
    
    async def handle_call_busy_signal(self, call_id: str):
        """Handle busy signal"""
        try:
            outcome = CallOutcome.BUSY_SIGNAL
            await self._update_call_outcome_realtime(call_id, outcome, "Line was busy")
        except Exception as e:
            logger.error(f"❌ Error handling busy signal: {str(e)}")
    
    async def handle_voicemail_detected(self, call_id: str):
        """Handle when voicemail is detected"""
        try:
            outcome = CallOutcome.VOICEMAIL
            await self._update_call_outcome_realtime(call_id, outcome, "Voicemail detected")
        except Exception as e:
            logger.error(f"❌ Error handling voicemail: {str(e)}")
    
    async def _update_call_outcome_realtime(self, call_id: str, outcome: CallOutcome, notes: str):
        """Update call outcome in real-time and emit to frontend"""
        try:
            if call_id not in self.active_calls:
                logger.warning(f"⚠️ Call not found for outcome update: {call_id}")
                return
            
            # Update call info
            self.active_calls[call_id]["outcome"] = outcome.value
            self.active_calls[call_id]["outcome_notes"] = notes
            self.active_calls[call_id]["outcome_updated_at"] = datetime.utcnow()
            
            # Store in outcomes tracking
            self.call_outcomes[call_id] = {
                "outcome": outcome.value,
                "notes": notes,
                "detected_at": datetime.utcnow(),
                "transcript": self.call_transcripts.get(call_id, [])
            }
            
            # Update lead in database
            try:
                from app.core.database import async_db
                from bson import ObjectId
                
                if async_db is not None:
                    lead_id = self.active_calls[call_id].get("lead_id")
                    
                    if lead_id:
                        # Update lead with outcome
                        update_result = await async_db.leads.update_one(
                            {"_id": ObjectId(lead_id)},
                            {"$set": {
                                "outcome": outcome.value,
                                "outcome_notes": notes,
                                "outcome_detected_at": datetime.utcnow(),
                                "status": "done" if outcome.value in ["not_interested", "interested", "callback_requested"] else "calling",
                                "last_updated": datetime.utcnow()
                            }}
                        )
                        
                        logger.info(f"✅ Database updated for lead {lead_id}: {outcome.value} (matched: {update_result.matched_count}, modified: {update_result.modified_count})")
                    else:
                        logger.warning(f"⚠️ No lead_id found for call {call_id}")
                else:
                    logger.warning("⚠️ Database not available for outcome update")
                    
            except Exception as db_error:
                logger.error(f"❌ Database update failed: {str(db_error)}")
            
            # Emit real-time update to frontend
            await self._emit_call_outcome_update(call_id, outcome.value, notes)
            
            logger.info(f"🎯 Real-time outcome detected: {call_id} -> {outcome.value} ({notes})")
            
        except Exception as e:
            logger.error(f"❌ Error updating real-time call outcome: {str(e)}")
            import traceback
            traceback.print_exc()
    
    async def process_transcript_chunk(self, call_id: str, transcript: str, speaker: str = "user"):
        """Process incoming transcript chunk for real-time analysis"""
        try:
            if not transcript or not transcript.strip():
                return
            
            logger.info(f"📝 Processing transcript for {call_id}: [{speaker}] {transcript}")
            
            # Analyze for outcomes
            outcome = await self.analyze_conversation_outcome(call_id, transcript, speaker)
            
            if outcome:
                logger.info(f"🎯 Outcome detected in real-time: {call_id} -> {outcome}")
                
                # If it's a final outcome, we might want to end the call gracefully
                if outcome in [CallOutcome.NOT_INTERESTED, CallOutcome.CALLBACK_REQUESTED]:
                    # Mark call as ready to complete
                    if call_id in self.active_calls:
                        self.active_calls[call_id]["ready_to_complete"] = True
            
        except Exception as e:
            logger.error(f"❌ Error processing transcript chunk: {str(e)}")
    
    def get_call_outcome_stats(self) -> Dict[str, int]:
        """Get statistics of call outcomes"""
        try:
            stats = {}
            for outcome in CallOutcome:
                stats[outcome.value] = 0
            
            # Count outcomes from active calls
            for call_info in self.active_calls.values():
                outcome = call_info.get("outcome")
                if outcome:
                    stats[outcome] = stats.get(outcome, 0) + 1
            
            # Count from completed outcomes
            for outcome_info in self.call_outcomes.values():
                outcome = outcome_info.get("outcome")
                if outcome:
                    stats[outcome] = stats.get(outcome, 0) + 1
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Error getting outcome stats: {str(e)}")
            return {}
    
    async def add_leads_to_queue(self, lead_ids: List[str], agent_id: str, user_id: str, db) -> Dict[str, Any]:
        """Add multiple leads to the call queue"""
        try:
            # Use the database passed from API route
            # Get lead details
            from bson import ObjectId
            
            # Convert string IDs to ObjectId
            object_ids = []
            for lead_id in lead_ids:
                try:
                    object_ids.append(ObjectId(lead_id))
                except Exception as e:
                    logger.warning(f"Invalid ObjectId: {lead_id}, error: {e}")
            
            leads = await db.leads.find({
                "_id": {"$in": object_ids},
                "user_id": user_id
            }).to_list(None)
            
            queued_count = 0
            for lead in leads:
                # Check if lead is already in queue or being called
                if not self._is_lead_in_queue_or_calling(str(lead["_id"])):
                    queue_item = {
                        "lead_id": str(lead["_id"]),
                        "name": lead.get("name", "Unknown"),
                        "phone": lead.get("phone", ""),
                        "agent_id": agent_id,
                        "user_id": user_id,
                        "status": CallStatus.QUEUED,
                        "queued_at": datetime.utcnow(),
                        "priority": lead.get("priority", "normal")
                    }
                    self.call_queue.append(queue_item)
                    queued_count += 1
            
            # Sort queue by priority
            self.call_queue.sort(key=lambda x: (
                0 if x["priority"] == "high" else 1,
                x["queued_at"]
            ))
            
            # Emit queue update
            await self._emit_queue_update()
            
            # Start processing queue
            asyncio.create_task(self._process_call_queue())
            
            return {
                "success": True,
                "queued_count": queued_count,
                "total_in_queue": len(self.call_queue),
                "message": f"Added {queued_count} leads to call queue"
            }
            
        except Exception as e:
            logger.error(f"❌ Error adding leads to queue: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def _is_lead_in_queue_or_calling(self, lead_id: str) -> bool:
        """Check if lead is already queued or being called"""
        # Check queue
        for item in self.call_queue:
            if item["lead_id"] == lead_id:
                return True
        
        # Check active calls
        for call_info in self.active_calls.values():
            if call_info.get("lead_id") == lead_id:
                return True
        
        return False
    
    async def _process_call_queue(self):
        """Process the call queue and initiate calls"""
        while self.call_queue and len(self.active_calls) < self.max_concurrent_calls:
            # Get next lead from queue
            next_lead = self.call_queue.pop(0)
            
            # Start the call
            await self._initiate_call(next_lead)
            
            # Small delay between calls
            await asyncio.sleep(1)
    
    async def _initiate_call(self, lead_info: Dict):
        """Initiate a call to a lead"""
        try:
            from app.services.twilio_service import twilio_service
            
            call_id = f"call_{lead_info['lead_id']}_{int(datetime.utcnow().timestamp())}"
            
            # Update lead status to calling
            lead_info["status"] = CallStatus.CALLING
            lead_info["call_started_at"] = datetime.utcnow()
            lead_info["call_id"] = call_id
            
            # Add to active calls
            self.active_calls[call_id] = lead_info
            
            # Emit status update
            await self._emit_call_status_update(call_id, CallStatus.CALLING)
            
            # Make the actual call using Twilio service
            call_result = await twilio_service.make_call(
                to_phone=lead_info["phone"],
                agent_id=lead_info["agent_id"],
                lead_id=lead_info["lead_id"]
            )
            
            if call_result.get("success"):
                # Update with Twilio call SID
                self.active_calls[call_id]["twilio_call_sid"] = call_result.get("call_sid")
                await self._emit_call_status_update(call_id, CallStatus.RINGING)
                logger.info(f"📞 Call initiated: {lead_info['name']} ({lead_info['phone']})")
            else:
                # Call failed to initiate
                await self._handle_call_failure(call_id, "Failed to initiate call")
                
        except Exception as e:
            logger.error(f"❌ Error initiating call: {str(e)}")
            await self._handle_call_failure(call_id, str(e))
    
    async def update_call_status(self, call_sid: str, status: str, additional_data: Dict = None):
        """Update call status from Twilio webhook"""
        try:
            # Find call by Twilio SID
            call_id = None
            for cid, call_info in self.active_calls.items():
                if call_info.get("twilio_call_sid") == call_sid:
                    call_id = cid
                    break
            
            if not call_id:
                logger.warning(f"⚠️ Call not found for SID: {call_sid}")
                return
            
            # Map Twilio status to our status
            status_mapping = {
                "ringing": CallStatus.RINGING,
                "in-progress": CallStatus.ANSWERED,
                "completed": CallStatus.COMPLETED,
                "busy": CallStatus.BUSY,
                "no-answer": CallStatus.NO_ANSWER,
                "failed": CallStatus.FAILED
            }
            
            mapped_status = status_mapping.get(status, status)
            
            # Update call info
            self.active_calls[call_id]["status"] = mapped_status
            self.active_calls[call_id]["last_updated"] = datetime.utcnow()
            
            if additional_data:
                self.active_calls[call_id].update(additional_data)
            
            # Emit status update
            await self._emit_call_status_update(call_id, mapped_status)
            
            # Handle call completion
            if mapped_status in [CallStatus.COMPLETED, CallStatus.FAILED, CallStatus.NO_ANSWER, CallStatus.BUSY]:
                await self._handle_call_completion(call_id)
            
            logger.info(f"📊 Call status updated: {call_id} -> {mapped_status}")
            
        except Exception as e:
            logger.error(f"❌ Error updating call status: {str(e)}")
    
    async def update_call_outcome(self, call_id: str, outcome: CallOutcome, notes: str = ""):
        """Update call outcome after conversation analysis"""
        try:
            if call_id not in self.active_calls:
                logger.warning(f"⚠️ Call not found: {call_id}")
                return
            
            # Update call info
            self.active_calls[call_id]["outcome"] = outcome
            self.active_calls[call_id]["outcome_notes"] = notes
            self.active_calls[call_id]["outcome_updated_at"] = datetime.utcnow()
            
            # Update lead in database
            db = get_db()
            db_instance = await db.__anext__()
            lead_id = self.active_calls[call_id]["lead_id"]
            
            from bson import ObjectId
            await db_instance.leads.update_one(
                {"_id": ObjectId(lead_id)},
                {"$set": {
                    "call_outcome": outcome,
                    "call_outcome_notes": notes,
                    "call_outcome_updated_at": datetime.utcnow(),
                    "last_call_status": self.active_calls[call_id]["status"]
                }}
            )
            
            # Emit outcome update
            await self._emit_call_outcome_update(call_id, outcome, notes)
            
            logger.info(f"📋 Call outcome updated: {call_id} -> {outcome}")
            
        except Exception as e:
            logger.error(f"❌ Error updating call outcome: {str(e)}")
    
    async def _handle_call_completion(self, call_id: str):
        """Handle call completion and cleanup"""
        try:
            call_info = self.active_calls.get(call_id)
            if not call_info:
                return
            
            # Update lead in database
            db = get_db()
            db_instance = await db.__anext__()
            
            from bson import ObjectId
            await db_instance.leads.update_one(
                {"_id": ObjectId(call_info["lead_id"])},
                {"$set": {
                    "last_call_status": call_info["status"],
                    "last_call_time": datetime.utcnow(),
                    "call_duration": call_info.get("duration", 0)
                }}
            )
            
            # Move to completed calls (keep for history)
            call_info["completed_at"] = datetime.utcnow()
            
            # Remove from active calls after delay (for UI to show completion)
            await asyncio.sleep(5)
            if call_id in self.active_calls:
                del self.active_calls[call_id]
            
            # Continue processing queue
            await self._process_call_queue()
            
            # Emit queue update
            await self._emit_queue_update()
            
        except Exception as e:
            logger.error(f"❌ Error handling call completion: {str(e)}")
    
    async def _handle_call_failure(self, call_id: str, error_message: str):
        """Handle call failure"""
        if call_id in self.active_calls:
            self.active_calls[call_id]["status"] = CallStatus.FAILED
            self.active_calls[call_id]["error"] = error_message
            await self._emit_call_status_update(call_id, CallStatus.FAILED)
            await self._handle_call_completion(call_id)
    
    async def _emit_queue_update(self):
        """Emit queue update to connected clients"""
        try:
            # Convert datetime objects to strings for JSON serialization
            queue_data = {
                "type": "queue_update",
                "queue": [
                    {
                        **item,
                        "queued_at": item["queued_at"].isoformat() if isinstance(item.get("queued_at"), datetime) else item.get("queued_at")
                    } for item in self.call_queue
                ],
                "queue_length": len(self.call_queue),
                "active_calls_count": len(self.active_calls)
            }
            await sio.emit("call_queue_update", queue_data)
        except Exception as e:
            logger.error(f"❌ Error emitting queue update: {str(e)}")
    
    async def _emit_call_status_update(self, call_id: str, status: CallStatus):
        """Emit call status update to connected clients"""
        try:
            call_info = self.active_calls.get(call_id, {})
            
            # Convert datetime objects to strings for JSON serialization
            serializable_call_info = {}
            for key, value in call_info.items():
                if isinstance(value, datetime):
                    serializable_call_info[key] = value.isoformat()
                else:
                    serializable_call_info[key] = value
            
            status_data = {
                "type": "call_status_update",
                "call_id": call_id,
                "status": status,
                "call_info": serializable_call_info
            }
            await sio.emit("call_status_update", status_data)
        except Exception as e:
            logger.error(f"❌ Error emitting call status update: {str(e)}")
    
    async def _emit_call_outcome_update(self, call_id: str, outcome: CallOutcome, notes: str):
        """Emit call outcome update to connected clients"""
        try:
            call_info = self.active_calls.get(call_id, {})
            
            # Convert datetime objects to strings for JSON serialization
            serializable_call_info = {}
            for key, value in call_info.items():
                if isinstance(value, datetime):
                    serializable_call_info[key] = value.isoformat()
                else:
                    serializable_call_info[key] = value
            
            outcome_data = {
                "type": "call_outcome_update",
                "call_id": call_id,
                "outcome": outcome,
                "notes": notes,
                "call_info": serializable_call_info
            }
            await sio.emit("call_outcome_update", outcome_data)
        except Exception as e:
            logger.error(f"❌ Error emitting call outcome update: {str(e)}")
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue and active calls status"""
        return {
            "queue": self.call_queue,
            "active_calls": list(self.active_calls.values()),
            "queue_length": len(self.call_queue),
            "active_calls_count": len(self.active_calls),
            "max_concurrent_calls": self.max_concurrent_calls
        }
    
    async def pause_queue(self):
        """Pause call queue processing"""
        # Implementation for pausing queue
        pass
    
    async def resume_queue(self):
        """Resume call queue processing"""
        await self._process_call_queue()

# Global instance
live_call_queue_service = LiveCallQueueService()