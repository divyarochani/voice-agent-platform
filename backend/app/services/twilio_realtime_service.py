"""
Twilio + GPT Realtime Mini Integration
Handles voice calls using Unified GPT Realtime Mini Service for STT/TTS
"""
import asyncio
import json
import base64
import logging
import hashlib
from typing import Optional, Dict, Any
from datetime import datetime
from twilio.twiml.voice_response import VoiceResponse, Connect, Stream
from app.services.byom_voice_service import byom_voice_service
from app.core.database import get_sync_db
from bson import ObjectId

logger = logging.getLogger(__name__)

# Import unified_service for voice conversations
try:
    from app.services.unified_realtime_service import unified_service
except ImportError:
    logger.warning("unified_realtime_service not available, using byom_voice_service")
    unified_service = byom_voice_service

# ── In-memory cache for agent/lead data (prevents blocking DB calls on every turn) ──
_call_data_cache = {}  # call_sid -> {"agent": {...}, "lead": {...}, "cached_at": timestamp}
_cache_ttl = 3600  # 1 hour TTL (calls don't last this long, but good to have cleanup)

# ── In-memory conversation state (prevents blocking DB writes on every turn) ──
_conversation_states = {}  # call_sid -> {"step": int, "history": [...], "created_at": timestamp}
_pending_db_writes = []  # Queue of DB writes to flush asynchronously

def cleanup_call_cache():
    """Remove expired call data from cache"""
    current_time = datetime.utcnow().timestamp()
    expired_calls = [
        call_sid for call_sid, data in _call_data_cache.items()
        if current_time - data.get("cached_at", 0) > _cache_ttl
    ]
    for call_sid in expired_calls:
        del _call_data_cache[call_sid]
    if expired_calls:
        logger.info(f"🧹 Cleaned {len(expired_calls)} expired call cache entries")

def clear_call_cache(call_sid: str):
    """Clear cache for a specific call when it ends"""
    if call_sid in _call_data_cache:
        del _call_data_cache[call_sid]
        logger.info(f"🗑️ Cleared cache for call {call_sid}")

def get_cache_stats():
    """Get cache statistics for monitoring"""
    return {
        "cached_calls": len(_call_data_cache),
        "cache_size_bytes": sum(
            len(str(data)) for data in _call_data_cache.values()
        )
    }

# ── Conversation state management (in-memory, async flush to DB) ──

def get_conversation_state(call_sid: str) -> dict:
    """Get conversation state from memory (instant, no DB query)"""
    if call_sid not in _conversation_states:
        _conversation_states[call_sid] = {
            "step": 1,
            "history": [],
            "created_at": datetime.utcnow().timestamp()
        }
        logger.info(f"📝 Created new conversation state for call {call_sid}")
    return _conversation_states[call_sid]

def update_conversation_state(call_sid: str, step: int, user_input: str, ai_response: str):
    """Update conversation state in memory (instant, no DB write)"""
    state = get_conversation_state(call_sid)
    state["step"] = step
    state["history"].append({"user": user_input, "agent": ai_response})
    # Keep only last 6 exchanges
    state["history"] = state["history"][-6:]
    logger.info(f"📝 Updated conversation state: step {step}, history length {len(state['history'])}")

def queue_call_log(call_sid: str, agent_id: str, lead_id: str, customer_speech: str, 
                   ai_response: str, language: str, status: str = "processed"):
    """Queue call log for async DB write (non-blocking)"""
    _pending_db_writes.append({
        "type": "call_log",
        "data": {
            "call_sid": call_sid,
            "agent_id": agent_id,
            "lead_id": lead_id,
            "customer_speech": customer_speech,
            "ai_response": ai_response,
            "language": language,
            "status": status,
            "created_at": datetime.utcnow()
        }
    })
    logger.info(f"📋 Queued call log for async write (queue size: {len(_pending_db_writes)})")

async def flush_conversation_state_to_db(call_sid: str, agent_id: str, lead_id: str):
    """Flush conversation state to DB asynchronously when call ends"""
    if call_sid not in _conversation_states:
        return
    
    state = _conversation_states[call_sid]
    
    try:
        # Use thread pool to avoid blocking
        import asyncio
        loop = asyncio.get_event_loop()
        
        def _write_to_db():
            db = get_sync_db()
            if db is None:
                return
            
            # Write conversation state
            db.conversation_states.update_one(
                {"call_sid": call_sid},
                {"$set": {
                    "agent_id": agent_id,
                    "lead_id": lead_id,
                    "step": state["step"],
                    "history": state["history"],
                    "updated_at": datetime.utcnow(),
                    "created_at": datetime.utcfromtimestamp(state["created_at"])
                }},
                upsert=True
            )
            
            # Write pending call logs
            if _pending_db_writes:
                logs_to_write = [w["data"] for w in _pending_db_writes if w["type"] == "call_log" and w["data"]["call_sid"] == call_sid]
                if logs_to_write:
                    db.call_logs.insert_many(logs_to_write)
                    # Remove written logs from queue
                    _pending_db_writes[:] = [w for w in _pending_db_writes if not (w["type"] == "call_log" and w["data"]["call_sid"] == call_sid)]
            
            logger.info(f"💾 Flushed conversation state and {len(logs_to_write) if 'logs_to_write' in locals() else 0} call logs to DB for call {call_sid}")
        
        # Run in thread pool to avoid blocking
        await loop.run_in_executor(None, _write_to_db)
        
        # Clear from memory
        del _conversation_states[call_sid]
        logger.info(f"🗑️ Cleared conversation state from memory for call {call_sid}")
        
    except Exception as e:
        logger.error(f"❌ Error flushing conversation state to DB: {e}")

def clear_conversation_state(call_sid: str):
    """Clear conversation state from memory (call this on call end)"""
    if call_sid in _conversation_states:
        del _conversation_states[call_sid]
        logger.info(f"🗑️ Cleared conversation state for call {call_sid}")

# Simple in-memory cache for audio files
_audio_cache = {}
_audio_cache_timestamps = {}

# Quick response cache for common inputs - EXPANDED
_quick_responses = {
    # Greetings
    "hi": {"en": "Hello! How are you?", "hi": "Namaste! Kaise hain aap?"},
    "hello": {"en": "Hi! How are you today?", "hi": "Namaste! Aaj kaise hain?"},
    "namaste": {"en": "Hello! How are you?", "hi": "Namaste! Kaise hain aap?"},
    
    # Positive responses
    "good": {"en": "Great! Let me tell you about our offer.", "hi": "Bahut accha! Main offer batata hun."},
    "fine": {"en": "Wonderful! I have something for you.", "hi": "Bahut badhiya! Aapke liye kuch hai."},
    "yes": {"en": "Perfect! Here are the details.", "hi": "Bilkul! Details yeh hain."},
    "haan": {"en": "Great! Let me explain.", "hi": "Accha! Main samjhata hun."},
    "ok": {"en": "Good! Let me continue.", "hi": "Theek hai! Main aage batata hun."},
    "okay": {"en": "Great! So here's what we have.", "hi": "Accha! Toh yeh hai hamare paas."},
    "thik": {"en": "Good! Let me tell you more.", "hi": "Accha! Main aur batata hun."},
    "theek": {"en": "Good! Let me tell you more.", "hi": "Accha! Main aur batata hun."},
    
    # Questions
    "what": {"en": "Let me explain our special offer.", "hi": "Main offer explain karta hun."},
    "kya": {"en": "We have a special offer for you.", "hi": "Aapke liye special offer hai."},
    "how": {"en": "It's very simple. Let me explain.", "hi": "Bahut simple hai. Main batata hun."},
    "kaise": {"en": "It's easy. I'll tell you.", "hi": "Aasan hai. Main batata hun."},
    "price": {"en": "Great question! The price is very affordable.", "hi": "Accha sawal! Price bahut affordable hai."},
    "kitna": {"en": "The cost is very reasonable.", "hi": "Cost bahut reasonable hai."},
    "cost": {"en": "The price is very competitive.", "hi": "Price bahut competitive hai."},
    
    # Interest indicators
    "interested": {"en": "Excellent! Let me share more details.", "hi": "Bahut badhiya! Main details share karta hun."},
    "tell": {"en": "Sure! Here's what we offer.", "hi": "Zaroor! Yeh hai hamara offer."},
    "batao": {"en": "Of course! Let me explain.", "hi": "Bilkul! Main samjhata hun."},
    "bataye": {"en": "Of course! Let me explain.", "hi": "Bilkul! Main samjhata hun."},
    "bataiye": {"en": "Of course! Let me explain.", "hi": "Bilkul! Main samjhata hun."},
}

def get_quick_response(user_input: str, language: str) -> str:
    """Get quick cached response for common inputs"""
    if not user_input:
        return None
        
    user_lower = user_input.lower().strip()
    lang_key = "en" if language == "English" else "hi"
    
    # Check for exact matches or contains
    for key, responses in _quick_responses.items():
        if key in user_lower or user_lower.startswith(key):
            return responses.get(lang_key)
    return None

def get_cached_response_key(user_input: str, language: str) -> str:
    """Generate cache key for user input"""
    if not user_input:
        return None
    return f"{user_input.lower().strip()}_{language}"

# Response cache for faster replies
_response_cache = {}
_response_cache_timestamps = {}
_cache_ttl = 3600  # 1 hour TTL

def get_cached_response(key: str) -> str:
    """Get cached response if exists and not expired"""
    if key in _response_cache:
        cached = _response_cache[key]
        if cached.get("expires_at", 0) > datetime.utcnow().timestamp():
            return cached.get("response")
        else:
            del _response_cache[key]
            if key in _response_cache_timestamps:
                del _response_cache_timestamps[key]
    return None

def cache_response(key: str, response: str):
    """Cache response for future use"""
    _response_cache[key] = {
        "response": response,
        "expires_at": datetime.utcnow().timestamp() + _cache_ttl
    }
    _response_cache_timestamps[key] = datetime.utcnow().timestamp()
    logger.info(f"📦 Cached response for key: {key[:30]}...")

def _clean_response_cache():
    """Remove old response cache entries"""
    current_time = datetime.utcnow().timestamp()
    expired_keys = [
        key for key, data in _response_cache.items()
        if data.get("expires_at", 0) < current_time
    ]
    for key in expired_keys:
        del _response_cache[key]
        del _response_cache_timestamps[key]
    if expired_keys:
        logger.info(f"🧹 Cleaned {len(expired_keys)} expired response cache entries")

def cleanup_response_cache():
    """Public function to cleanup response cache"""
    _clean_response_cache()

def get_cached_response_v2(key: str) -> str:
    """Get cached response if exists (v2 with timestamp check)"""
    if key in _response_cache:
        cached = _response_cache[key]
        if cached.get("expires_at", 0) > datetime.utcnow().timestamp():
            return cached.get("response")
        else:
            del _response_cache[key]
            if key in _response_cache_timestamps:
                del _response_cache_timestamps[key]
    return None

def cleanup_response_cache_v2():
    """Public function to cleanup response cache (v2)"""
    current_time = datetime.utcnow().timestamp()
    expired_keys = [
        key for key, data in _response_cache.items()
        if data.get("expires_at", 0) < current_time
    ]
    for key in expired_keys:
        del _response_cache[key]
        del _response_cache_timestamps[key]
    if expired_keys:
        logger.info(f"🧹 Cleaned {len(expired_keys)} expired response cache entries (v2)")

def get_cached_audio_url(text: str, voice_engine: str, voice_id: str, language: str) -> str:
    """Get cached audio URL if exists"""
    cache_key = hashlib.md5(f"{text}_{voice_engine}_{voice_id}_{language}".encode()).hexdigest()
    if cache_key in _audio_cache:
        # Check if expired
        if cache_key in _audio_cache_timestamps:
            current_time = datetime.utcnow().timestamp()
            if current_time - _audio_cache_timestamps[cache_key] > _cache_ttl:
                del _audio_cache[cache_key]
                del _audio_cache_timestamps[cache_key]
                return None
        return _audio_cache.get(cache_key)
    return None

def cache_audio_url(text: str, voice_engine: str, voice_id: str, language: str, audio_url: str):
    """Cache audio URL for future use"""
    cache_key = hashlib.md5(f"{text}_{voice_engine}_{voice_id}_{language}".encode()).hexdigest()
    _audio_cache[cache_key] = audio_url
    _audio_cache_timestamps[cache_key] = datetime.utcnow().timestamp()
    logger.info(f"📦 Cached audio for key: {cache_key[:8]}...")

def _clean_audio_cache():
    """Remove old audio cache entries"""
    current_time = datetime.utcnow().timestamp()
    expired_keys = [
        key for key, timestamp in _audio_cache_timestamps.items()
        if current_time - timestamp > _cache_ttl
    ]
    for key in expired_keys:
        del _audio_cache[key]
        del _audio_cache_timestamps[key]
    if expired_keys:
        logger.info(f"🧹 Cleaned {len(expired_keys)} expired audio cache entries")

def cleanup_audio_cache():
    """Public function to cleanup audio cache"""
    _clean_audio_cache()

def get_cached_audio_url_v2(text: str, voice_engine: str, voice_id: str, language: str) -> str:
    """Get cached audio URL if exists (v2 with timestamp check)"""
    cache_key = hashlib.md5(f"{text}_{voice_engine}_{voice_id}_{language}".encode()).hexdigest()
    if cache_key in _audio_cache:
        # Check if expired
        if cache_key in _audio_cache_timestamps:
            current_time = datetime.utcnow().timestamp()
            if current_time - _audio_cache_timestamps[cache_key] > _cache_ttl:
                del _audio_cache[cache_key]
                del _audio_cache_timestamps[cache_key]
                return None
        return _audio_cache.get(cache_key)
    return None

def cleanup_audio_cache_v2():
    """Public function to cleanup audio cache (v2)"""
    current_time = datetime.utcnow().timestamp()
    expired_keys = [
        key for key, timestamp in _audio_cache_timestamps.items()
        if current_time - timestamp > _cache_ttl
    ]
    for key in expired_keys:
        del _audio_cache[key]
        del _audio_cache_timestamps[key]
    if expired_keys:
        logger.info(f"🧹 Cleaned {len(expired_keys)} expired audio cache entries (v2)")

def cleanup_all_caches():
    """Public function to cleanup all caches"""
    try:
        from app.services.call_engine import cleanup_ai_cache_v2
        cleanup_ai_cache_v2()
    except Exception as e:
        logger.error(f"Error cleaning AI cache: {e}")
    
    try:
        from app.services.user_initiated_whatsapp_service import cleanup_whatsapp_cache_v2
        cleanup_whatsapp_cache_v2()
    except Exception as e:
        logger.error(f"Error cleaning WhatsApp cache: {e}")
    
    cleanup_audio_cache_v2()
    cleanup_response_cache_v2()

class TwilioRealtimeHandler:
    """
    Handles Twilio voice calls with Unified GPT Realtime Mini Service
    """
    
    def __init__(self):
        self.active_calls = {}  # Store active call sessions
        
    async def start_call(self, call_sid: str, agent_id: str, lead_id: str):
        """Start a new call session with Unified Realtime Service"""
        try:
            # Get agent and lead data
            db = get_sync_db()
            if db is None:
                logger.error("Database not available")
                return None
                
            agent = db.agents.find_one({"agent_id": agent_id})
            lead = db.leads.find_one({"_id": ObjectId(lead_id)})
            
            if not agent or not lead:
                logger.error(f"Agent or lead not found: {agent_id}, {lead_id}")
                return None
            
            # Create personalized script
            script = agent.get("script", "")
            language = agent.get("language", "Hindi")
            personalized_script = script.replace("{customer_name}", lead.get("name", ""))
            
            # Create voice conversation using unified service
            success = await unified_service.create_voice_conversation(personalized_script, language)
            
            if not success:
                logger.error("Failed to create voice conversation")
                return None
            
            # Store the session
            self.active_calls[call_sid] = {
                "agent_id": agent_id,
                "lead_id": lead_id,
                "agent": agent,
                "lead": lead,
                "script": personalized_script,
                "language": language,
                "conversation_log": []
            }
            
            logger.info(f"Started Unified Realtime session for call {call_sid}")
            return True
            
        except Exception as e:
            logger.error(f"Error starting call session: {e}")
            return None
    
    async def handle_audio_stream(self, call_sid: str, audio_data: bytes):
        """Handle incoming audio from Twilio stream"""
        if call_sid not in self.active_calls:
            logger.error(f"No active session for call {call_sid}")
            return
        
        session = self.active_calls[call_sid]
        
        try:
            # Send audio to Unified Realtime Service
            await unified_service.send_audio(audio_data)
            
        except Exception as e:
            logger.error(f"Error handling audio stream: {e}")
    
    async def commit_audio_and_get_response(self, call_sid: str):
        """Commit audio buffer and get AI response"""
        if call_sid not in self.active_calls:
            logger.error(f"No active session for call {call_sid}")
            return None
        
        session = self.active_calls[call_sid]
        
        try:
            # Commit audio buffer to trigger response
            await unified_service.commit_audio()
            
            # Listen for response (this would be handled in a separate task)
            # For now, return a placeholder
            return "Response will be handled via WebSocket events"
            
        except Exception as e:
            logger.error(f"Error getting AI response: {e}")
            return None
    
    async def end_call(self, call_sid: str):
        """End call session and cleanup"""
        if call_sid in self.active_calls:
            session = self.active_calls[call_sid]
            realtime_service = session["realtime_service"]
            
            try:
                await realtime_service.disconnect()
                logger.info(f"Ended Realtime API session for call {call_sid}")
            except Exception as e:
                logger.error(f"Error ending call session: {e}")
            
            # Remove from active calls
            del self.active_calls[call_sid]
    
    def generate_twiml_for_realtime(self, call_sid: str, agent_id: str, lead_id: str):
        """Generate TwiML to connect Twilio to Realtime API via WebSocket"""
        response = VoiceResponse()
        
        # Start the call with a greeting
        response.say(
            "Namaste! Main aapse connect ho raha hun. Ek moment please...", 
            voice="Polly.Aditi", 
            language="hi-IN"
        )
        
        # Connect to WebSocket stream for real-time audio
        connect = Connect()
        stream = Stream(
            url=f"wss://your-server.com/ws/call/{call_sid}?agent_id={agent_id}&lead_id={lead_id}",
            track="both_tracks"  # Send both incoming and outgoing audio
        )
        connect.append(stream)
        response.append(connect)
        
        return str(response)

# Global handler instance
twilio_realtime_handler = TwilioRealtimeHandler()

def create_realtime_voice_response(agent_id: str, lead_id: str, call_sid: str):
    """
    Create TwiML response that uses Realtime API for voice processing
    """
    try:
        # For now, create a hybrid approach:
        # 1. Use Realtime API for conversation logic
        # 2. Use Twilio's built-in TTS for immediate response
        # 3. Later we can implement full WebSocket streaming
        
        db = get_sync_db()
        if db is None:
            # Fallback response
            response = VoiceResponse()
            response.say("Database connection issue. Please try again later.", voice="Polly.Aditi", language="hi-IN")
            return str(response)
        
        agent = db.agents.find_one({"agent_id": agent_id})
        lead = db.leads.find_one({"_id": ObjectId(lead_id)})
        
        if not agent or not lead:
            response = VoiceResponse()
            response.say("Agent or lead information not found.", voice="Polly.Aditi", language="hi-IN")
            return str(response)
        
        # Get script and personalize it
        script = agent.get("script", "")
        language = agent.get("language", "Hindi")
        
        # Extract first line for initial greeting
        lines = script.split("\n")
        intro_line = ""
        for line in lines:
            if line.strip() and not line.strip().startswith("//"):
                intro_line = line.strip()
                break
        
        if not intro_line:
            intro_line = "Namaste! Main aapko ek offer ke baare mein batana chahta tha."
        
        # Personalize with lead name
        intro_line = intro_line.replace("{customer_name}", lead.get("name", ""))
        intro_line = intro_line.replace("Hi ,", "Hi").replace("Hello ,", "Hello")
        
        # Map language to Twilio voice
        if language == "English":
            twilio_voice = "Polly.Joanna"
            twilio_language = "en-US"
        elif language == "Hindi":
            twilio_voice = "Polly.Aditi"
            twilio_language = "hi-IN"
        else:  # Hinglish
            twilio_voice = "Polly.Aditi"
            twilio_language = "hi-IN"
        
        # Create TwiML response
        response = VoiceResponse()
        
        # For now, use traditional Gather approach but with Realtime API for conversation logic
        from twilio.twiml.voice_response import Gather
        gather = Gather(
            input="speech",
            timeout=8,
            speech_timeout="auto",
            action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
            method="POST",
            language=twilio_language
        )
        gather.say(intro_line, voice=twilio_voice, language=twilio_language)
        response.append(gather)
        
        # Fallback if no response
        response.say("Koi jawab nahi mila. Hum baad mein dobara call karenge.", voice=twilio_voice, language=twilio_language)
        
        return str(response)
        
    except Exception as e:
        logger.error(f"Error creating realtime voice response: {e}")
        response = VoiceResponse()
        response.say("Technical problem hai. Hum baad mein call karenge.", voice="Polly.Aditi", language="hi-IN")
        return str(response)

# ==================== SIMPLIFIED REALTIME INTEGRATION ====================

async def create_unified_realtime_response(agent_id: str, lead_id: str, call_sid: str):
    """
    Create TwiML using actual agent script from database with proper business name handling
    """
    import time
    import tempfile
    import os
    import asyncio
    from app.services.tts_service import text_to_speech
    from app.core.config import settings
    
    start_time = time.time()
    stage1_time = 0
    stage2_time = 0
    stage3_time = 0
    
    # Initialize default values
    intro_line = "Namaste! Main aapko baad mein call karunga."
    language = "Hindi"
    voice = "Polly.Aditi"
    lang_code = "hi-IN"
    voice_engine = "azure_speech"
    voice_id = "hi-IN-SwaraNeural"
    business_name = "our business"
    
    try:
        logger.info(f"Creating TwiML for call {call_sid} using agent script")
        
        # Get agent and lead data from database with timeout protection
        from app.core.database import get_sync_db
        
        agent = None
        lead = None
        
        try:
            # Add timeout protection for database operations
            db = get_sync_db()
            
            if db is not None:
                # Quick database queries with minimal data - use projection for speed
                if agent_id:
                    agent_start = time.time()
                    agent = db.agents.find_one(
                        {"agent_id": agent_id}, 
                        {"script": 1, "language": 1, "business_name": 1, "voice_engine": 1, "voice_id": 1, "_id": 0}
                    )
                    stage1_time += time.time() - agent_start
                
                if lead_id and len(lead_id) == 24:
                    lead_start = time.time()
                    lead = db.leads.find_one(
                        {"_id": ObjectId(lead_id)}, 
                        {"name": 1, "_id": 0}  # Only get name field
                    )
                    stage1_time += time.time() - lead_start
        except Exception as db_error:
            logger.error(f"Database error (using fallback): {db_error}")
            # Continue with fallback values
        
        # Use cached agent data if available (skip DB query for repeat calls)
        if agent_id and not agent:
            agent = getattr(create_unified_realtime_response, '_cached_agent', None)
        
        if lead_id and not lead:
            lead = getattr(create_unified_realtime_response, '_cached_lead', None)
        
        logger.info(f"Stage 1 (DB queries): {stage1_time*1000:.2f}ms")
        
        # Get the actual script from agent (generated by frontend)
        if agent and agent.get("script"):
            script = agent.get("script", "")
            language = agent.get("language", "Hindi")
            business_name = agent.get("business_name", "our business")
            # Always use Azure Speech — voice_id is the one selected in the UI
            voice_engine = "azure_speech"
            voice_id = agent.get("voice_id", "hi-IN-SwaraNeural")
            logger.info(f"🎤 Agent voice settings: engine=azure_speech, voice_id={voice_id}")
            
            # Parse script sections to get the proper opening line
            script_sections = parse_script_sections(script)
            intro_line = script_sections.get("OPENING", "")
            
            # If no OPENING section found, extract first line as before
            if not intro_line:
                lines = script.split("\n")
                for line in lines[:5]:  # Only check first 5 lines for performance
                    clean_line = line.strip()
                    if clean_line and not clean_line.startswith("//") and not clean_line.startswith("#"):
                        intro_line = clean_line
                        break
            
            # Personalize with lead name and business name
            if lead and lead.get("name"):
                intro_line = intro_line.replace("{customer_name}", lead.get("name"))
            else:
                intro_line = intro_line.replace("{customer_name}", "")
            
            # Ensure business name is included
            intro_line = intro_line.replace("{business_name}", business_name)
            
            # Clean up any remaining placeholders
            intro_line = intro_line.replace("{", "").replace("}", "")
            
            # If business name is still not in the intro, add it
            if business_name.lower() not in intro_line.lower() and business_name != "our business":
                if language == "English":
                    if "hello" in intro_line.lower() or "hi" in intro_line.lower():
                        intro_line = intro_line.replace("Hello", f"Hello! This is calling from {business_name}")
                        intro_line = intro_line.replace("Hi", f"Hi! This is calling from {business_name}")
                    else:
                        intro_line = f"Hello! This is calling from {business_name}. {intro_line}"
                else:
                    if "namaste" in intro_line.lower():
                        intro_line = intro_line.replace("Namaste", f"Namaste! Main {business_name} se bol raha hun")
                    else:
                        intro_line = f"Namaste! Main {business_name} se bol raha hun. {intro_line}"
            
            logger.info(f"Using agent script intro with business name: {intro_line[:50]}...")
        
        # Cache agent data for next call (skip DB query next time)
        if agent_id and agent:
            create_unified_realtime_response._cached_agent = agent
        if lead_id and lead:
            create_unified_realtime_response._cached_lead = lead
        
        logger.info(f"Stage 1 (DB queries): {stage1_time*1000:.2f}ms")
        
        # Get voice settings based on language
        if language == "English":
            voice = "Polly.Joanna"
            lang_code = "en-US"
        else:
            voice = "Polly.Aditi"
            lang_code = "hi-IN"
        
        logger.info(f"🎤 Voice settings: engine={voice_engine}, voice_id={voice_id}, language={language}")
        
        # Check if we have cached audio for this intro line
        stage2_start = time.time()
        cached_url = get_cached_audio_url(intro_line, voice_engine, voice_id, language)
        stage2_time = time.time() - stage2_start
        
        logger.info(f"Stage 2 (cache check): {stage2_time*1000:.2f}ms, cached={cached_url is not None}")
        
        # Get the actual script from agent (generated by frontend)
        if agent and agent.get("script"):
            try:
                fallback_text = "I'll call you back later. Thank you!" if language == "English" else "Main baad mein call karunga. Dhanyawad!"
                cached_fallback = get_cached_audio_url(fallback_text, voice_engine, voice_id, language)
                
                # Generate both audios in parallel if not cached
                audio_url = None
                fallback_audio_url = None
                
                if cached_url and cached_fallback:
                    # Both cached - instant response!
                    logger.info(f"⚡⚡ Using cached audio for both intro and fallback")
                    audio_url = cached_url
                    fallback_audio_url = cached_fallback
                elif cached_url:
                    # Only intro cached, generate fallback
                    logger.info(f"⚡ Using cached intro audio: {cached_url}")
                    audio_url = cached_url
                    
                    try:
                        fallback_audio = await text_to_speech(
                            text=fallback_text,
                            engine=voice_engine,
                            voice_id=voice_id,
                            language=language
                        )
                        
                        if fallback_audio and len(fallback_audio) > 1000:
                            static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../static")
                            static_dir = os.path.abspath(static_dir)
                            os.makedirs(static_dir, exist_ok=True)
                            fallback_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                            fallback_temp.write(fallback_audio)
                            fallback_temp.close()
                            fallback_audio_url = f"{settings.APP_URL}/static/{os.path.basename(fallback_temp.name)}?t={int(time.time())}"
                            cache_audio_url(fallback_text, voice_engine, voice_id, language, fallback_audio_url)
                    except Exception as e:
                        logger.warning(f"⚠️ Fallback generation failed: {e}")
                else:
                    # Generate both in parallel for speed
                    logger.info(f"🚀 Generating intro and fallback audio in parallel using {voice_engine}")
                    logger.info(f"🚀 Intro text: {intro_line[:100]}...")
                    
                    intro_task = text_to_speech(text=intro_line, engine=voice_engine, voice_id=voice_id, language=language)
                    fallback_task = text_to_speech(text=fallback_text, engine=voice_engine, voice_id=voice_id, language=language)
                    
                    # Wait for both to complete
                    intro_audio, fallback_audio = await asyncio.gather(intro_task, fallback_task, return_exceptions=True)
                    
                    logger.info(f"🚀 Audio generation complete: intro={type(intro_audio)}, fallback={type(fallback_audio)}")
                    
                    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../static")
                    static_dir = os.path.abspath(static_dir)
                    os.makedirs(static_dir, exist_ok=True)
                    
                    # Process intro audio
                    if not isinstance(intro_audio, Exception) and intro_audio and len(intro_audio) > 1000:
                        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                        temp_file.write(intro_audio)
                        temp_file.close()
                        audio_url = f"{settings.APP_URL}/static/{os.path.basename(temp_file.name)}?t={int(time.time())}"
                        cache_audio_url(intro_line, voice_engine, voice_id, language, audio_url)
                        logger.info(f"✅ Generated intro audio: {audio_url}")
                    else:
                        logger.error(f"❌ Intro audio failed")
                        raise Exception(f"{voice_engine} returned invalid intro audio")
                    
                    # Process fallback audio
                    if not isinstance(fallback_audio, Exception) and fallback_audio and len(fallback_audio) > 1000:
                        fallback_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                        fallback_temp.write(fallback_audio)
                        fallback_temp.close()
                        fallback_audio_url = f"{settings.APP_URL}/static/{os.path.basename(fallback_temp.name)}?t={int(time.time())}"
                        cache_audio_url(fallback_text, voice_engine, voice_id, language, fallback_audio_url)
                        logger.info(f"✅ Generated fallback audio: {fallback_audio_url}")
                    else:
                        logger.warning(f"⚠️ Fallback audio failed, will use Twilio TTS")
                
                # Build TwiML with audio playback (outside the if/else blocks)
                webhook_url = f"/api/twilio/realtime-gather?agent_id={agent_id}&amp;lead_id={lead_id}&amp;call_sid={call_sid}"
                
                if audio_url:
                    if fallback_audio_url:
                        # Use Azure Speech for both intro and fallback
                        twiml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="speech" timeout="15" speechTimeout="auto" language="{lang_code}" method="POST" action="{webhook_url}">
        <Play>{audio_url}</Play>
    </Gather>
    <Play>{fallback_audio_url}</Play>
    <Hangup/>
</Response>'''
                    else:
                        # Use Azure Speech for intro, Twilio TTS for fallback only
                        twiml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="speech" timeout="15" speechTimeout="auto" language="{lang_code}" method="POST" action="{webhook_url}">
        <Play>{audio_url}</Play>
    </Gather>
    <Say voice="{voice}" language="{lang_code}">{fallback_text}</Say>
    <Hangup/>
</Response>'''
                    
                    logger.info(f"✅ Generated TwiML using {voice_engine} audio: {len(twiml)} characters")
                    return twiml
                else:
                    logger.error(f"❌ No audio URL generated")
                    raise Exception("Failed to generate audio URL")
                    
            except Exception as tts_error:
                logger.error(f"❌ {voice_engine} TTS failed with error: {tts_error}")
                import traceback
                traceback.print_exc()
                logger.warning(f"Falling back to Twilio TTS")
            
            # Fallback to Twilio TTS if custom voice fails
            webhook_url = f"/api/twilio/realtime-gather?agent_id={agent_id}&amp;lead_id={lead_id}&amp;call_sid={call_sid}"
            
            logger.warning(f"⚠️ Using Twilio TTS fallback with voice: {voice}")
            
            twiml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather input="speech" timeout="15" speechTimeout="auto" language="{lang_code}" method="POST" action="{webhook_url}">
        <Say voice="{voice}" language="{lang_code}">{intro_line}</Say>
    </Gather>
    <Say voice="{voice}" language="{lang_code}">Main baad mein call karunga. Dhanyawad!</Say>
    <Hangup/>
</Response>'''
            
            logger.info(f"Generated TwiML using Twilio TTS fallback: {len(twiml)} characters")
            return twiml
        
    except Exception as e:
        logger.error(f"❌❌❌ CRITICAL ERROR in create_unified_realtime_response: {e}")
        import traceback
        traceback.print_exc()
        logger.error(f"Error details: agent_id={agent_id}, lead_id={lead_id}, call_sid={call_sid}")
        # Ultra-simple fallback that should never fail
        return '''<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="Polly.Aditi" language="hi-IN">Namaste! Technical issue hai. Main baad mein call karunga.</Say>
    <Hangup/>
</Response>'''

async def handle_realtime_gather(agent_id: str, lead_id: str, call_sid: str, speech_result: str):
    """
    Handle user speech input using Llama 3.3 70B for intelligent responses
    """
    import time
    start_time = time.time()
    stage1_time = 0
    stage2_time = 0
    stage3_time = 0
    
    try:
        logger.info(f"⏱️ [LATENCY START] Processing speech: '{speech_result}' for call {call_sid}")
        
        # Stage 1: Get agent and lead data (OPTIMIZED - use cache to avoid blocking DB calls)
        db_query_start = time.time()
        
        # Check cache first (agent/lead data doesn't change during call)
        if call_sid in _call_data_cache:
            cached_data = _call_data_cache[call_sid]
            agent = cached_data.get("agent")
            lead = cached_data.get("lead")
            db_query_time = time.time() - db_query_start
            stage1_time += db_query_time
            logger.info(f"⚡⚡ Using cached agent/lead data (0ms DB query)")
            logger.info(f"⏱️ [LATENCY] Stage 1 - Cached lookup: {db_query_time*1000:.2f}ms")
            print(f"⏱️ [LATENCY] Stage 1 - Cached lookup: {db_query_time*1000:.2f}ms")
        else:
            # First turn - fetch from DB and cache
            db = get_sync_db()
            if db is None:
                logger.error("Database not available")
                response = VoiceResponse()
                response.say("Technical issue. Please try again later.", voice="Polly.Aditi", language="hi-IN")
                response.hangup()
                return str(response)
            
            # Fetch agent and lead data (only happens once per call)
            agent = db.agents.find_one({"agent_id": agent_id}) if agent_id else None
            lead = db.leads.find_one({"_id": ObjectId(lead_id)}) if lead_id and len(lead_id) == 24 else None
            db_query_time = time.time() - db_query_start
            stage1_time += db_query_time
            
            # Cache for subsequent turns
            _call_data_cache[call_sid] = {
                "agent": agent,
                "lead": lead,
                "cached_at": datetime.utcnow().timestamp()
            }
            
            logger.info(f"💾 Cached agent/lead data for call {call_sid}")
            logger.info(f"⏱️ [LATENCY] Stage 1 - DB queries (first turn): {db_query_time*1000:.2f}ms")
            print(f"⏱️ [LATENCY] Stage 1 - DB queries (first turn): {db_query_time*1000:.2f}ms")
        
        if not agent:
            agent = {"script": "", "language": "Hindi", "business_name": "", "voice_engine": "azure_speech", "voice_id": "hi-IN-SwaraNeural"}
        if not lead:
            lead = {"name": "Customer"}
        
        script = agent.get("script", "")
        language = agent.get("language", "English")
        business_name = agent.get("business_name", "our business")
        customer_name = lead.get("name", "")
        # Always use Azure Speech — voice_id is the one user selected in UI
        voice_engine = "azure_speech"
        voice_id = agent.get("voice_id", "hi-IN-SwaraNeural")
        
        # Map language to voice for fallback
        voice = "Polly.Joanna" if language == "English" else "Polly.Aditi"
        lang = "en-US" if language == "English" else "hi-IN"
        
        # Check if user wants to end call
        negative_words = ["nahi", "no", "not interested", "busy", "baad mein", "later"]
        if speech_result and any(word in speech_result.lower() for word in negative_words):
            logger.info(f"User not interested, ending call")
            
            # Save interaction
            try:
                db.call_logs.insert_one({
                    "call_sid": call_sid,
                    "agent_id": agent_id,
                    "lead_id": lead_id,
                    "customer_speech": speech_result,
                    "ai_response": "Call ended - not interested",
                    "language": language,
                    "status": "ended_not_interested",
                    "created_at": datetime.utcnow()
                })
                
                if lead_id and len(lead_id) == 24:
                    db.leads.update_one(
                        {"_id": ObjectId(lead_id)},
                        {"$set": {"outcome": "not_interested", "status": "done", "called_at": datetime.utcnow()}}
                    )
            except Exception as e:
                logger.error(f"Error saving not interested status: {e}")
            
            # Try to use Azure Speech for goodbye message
            try:
                from app.services.tts_service import text_to_speech
                from app.core.config import settings
                import tempfile
                import os
                
                goodbye = "No problem. Have a great day!" if language == "English" else "Koi baat nahi. Aapka din shubh ho!"
                
                logger.info(f"🔊 Generating not-interested goodbye with {voice_engine}")
                goodbye_audio = await text_to_speech(
                    text=goodbye,
                    engine=voice_engine,
                    voice_id=voice_id,
                    language=language
                )
                
                if goodbye_audio and len(goodbye_audio) > 1000:
                    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../static")
                    static_dir = os.path.abspath(static_dir)
                    os.makedirs(static_dir, exist_ok=True)
                    
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                    temp_file.write(goodbye_audio)
                    temp_file.close()
                    
                    audio_url = f"{settings.APP_URL}/static/{os.path.basename(temp_file.name)}?t={int(time.time())}"
                    
                    response = VoiceResponse()
                    response.play(audio_url)
                    response.hangup()
                    logger.info(f"✅ Using {voice_engine} for not-interested goodbye")
                    return str(response)
                else:
                    raise Exception("Audio too small")
                    
            except Exception as audio_error:
                logger.warning(f"⚠️ Azure Speech failed for goodbye: {audio_error}, using Twilio TTS")
            
            # Fallback to Twilio TTS
            response = VoiceResponse()
            goodbye = "No problem. Have a great day!" if language == "English" else "Koi baat nahi. Aapka din shubh ho!"
            response.say(goodbye, voice=voice, language=lang)
            response.hangup()
            return str(response)
        
        # ✅ AI-DRIVEN SCRIPT FOLLOWING — reads script from DB, tracks progress, no loops
        try:
            import asyncio

            # ── Load conversation state (OPTIMIZED - from memory, no DB query) ──
            state = get_conversation_state(call_sid)
            conversation_step = state["step"]
            conversation_history = state["history"]
            
            logger.info(f"⚡ Loaded conversation state from memory: step {conversation_step}, history length {len(conversation_history)}")

            # ── Prepare script (from DB, placeholders replaced) ──────────────
            clean_script = script.replace("{customer_name}", customer_name).replace("{business_name}", business_name)
            clean_script = clean_script.replace("{", "").replace("}", "")

            # Build ordered list of script lines (skip comments/headers/empty)
            script_lines = []
            for line in clean_script.split("\n"):
                stripped = line.strip()
                if (stripped
                        and not stripped.startswith("//")
                        and not stripped.startswith("#")
                        and not stripped.upper() == stripped  # skip ALL-CAPS section headers
                        and len(stripped) > 3):
                    clean = stripped.lstrip("- ").strip()
                    if clean:
                        script_lines.append(clean)

            total_lines = len(script_lines)
            logger.info(f"📜 Script has {total_lines} lines. Currently at step {conversation_step}.")

            # ── Build conversation history text ───────────────────────────────
            history_text = ""
            if conversation_history:
                history_text = "\n".join([
                    f"Customer: {h['user']}\nAgent: {h['agent']}"
                    for h in conversation_history
                ])

            # ── Determine next script line(s) to deliver ──────────────────────
            # Give AI the CURRENT line plus a couple ahead so it knows where
            # the conversation should be heading, but stays on track.
            current_idx = min(conversation_step - 1, total_lines - 1)
            upcoming_lines = script_lines[current_idx: current_idx + 3]
            upcoming_text = "\n".join([f"{i+1}. {l}" for i, l in enumerate(upcoming_lines)])

            # ── System prompt (OPTIMIZED - only send upcoming lines, not full script) ───
            # Token savings: ~500-2000 tokens per turn by sending only upcoming_text instead of clean_script
            logger.info(f"📊 Prompt optimization: Sending {len(upcoming_text)} chars (upcoming lines) instead of {len(clean_script)} chars (full script)")
            
            if language == "English":
                system_prompt = f"""You are a professional sales agent on a live phone call for {business_name}.

YOUR NEXT SCRIPT LINES (step {conversation_step} of {total_lines}):
{upcoming_text}

RECENT CONVERSATION:
{history_text if history_text else "This is the first response."}

CUSTOMER JUST SAID: "{speech_result}"

RULES:
1. Deliver the NEXT script line naturally based on what customer said.
2. If customer greets you, respond warmly in ONE sentence then move to next script line.
3. If customer asks off-script question about {business_name}, answer briefly then return to script.
4. If you don't know, say "Great question! Our team can help with that." and continue script.
5. MAX 30 words. Sound natural, not robotic.
6. Respond ONLY in English."""
            else:
                system_prompt = f"""Aap {business_name} ke professional sales agent hain aur live phone call par hain.

AAPKI AGLI SCRIPT LINES (step {conversation_step} of {total_lines}):
{upcoming_text}

RECENT BAATCHEET:
{history_text if history_text else "Yeh pehla jawab hai."}

CUSTOMER NE KAHA: "{speech_result}"

RULES:
1. Customer ke jawab ke hisaab se agli script line naturally deliver karein.
2. Agar customer greet kare, ek sentence mein warmly jawab dein phir agli line par aayein.
3. Agar customer {business_name} ke baare mein off-script sawal kare, briefly jawab dein phir script par wapas aayein.
4. Agar pata nahi, bolein "Accha sawal! Hamare team madad karegi." aur script continue karein.
5. MAX 30 words. Natural bolein, robotic nahi.
6. SIRF {'Hinglish (Hindi + English mix)' if language == 'Hinglish' else 'Hindi'} mein bolein."""

            messages_for_ai = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": speech_result}
            ]

            # ── Call AI ───────────────────────────────────────────────────────
            ai_start = time.time()
            logger.info(f"🤖 Generating response for step {conversation_step}/{total_lines}: '{speech_result}'")

            try:
                ai_response = await asyncio.wait_for(
                    byom_voice_service.generate_text_response(messages_for_ai, temperature=0.4, max_tokens=80),
                    timeout=5.0
                )
                stage2_time = time.time() - ai_start
                logger.info(f"✅ AI response in {stage2_time*1000:.0f}ms (step {conversation_step}): '{ai_response}'")
            except asyncio.TimeoutError:
                stage2_time = time.time() - ai_start
                logger.warning(f"⚠️ AI timeout at step {conversation_step}, using next script line directly")
                ai_response = script_lines[current_idx] if script_lines else (
                    "Thank you for your time." if language == "English" else "Aapke samay ke liye dhanyawad."
                )

            # Truncate if too long
            if ai_response:
                words = ai_response.split()
                if len(words) > 35:
                    ai_response = " ".join(words[:35])

            # ── Advance conversation step (OPTIMIZED - in memory, no DB write) ──
            update_conversation_state(call_sid, conversation_step + 1, speech_result, ai_response)

            logger.info(f"🚀 Final response (step {conversation_step} → {conversation_step+1}): {ai_response}")
            stage2_time = stage2_time if 'stage2_time' in dir() else 0.001

        except Exception as e:
            logger.error(f"❌ Script selection error: {e}")
            import traceback
            traceback.print_exc()
            ai_response = "Thank you for your time." if language == "English" else "Aapke samay ke liye dhanyawad."
            stage2_time = 0
        
        # Queue interaction for async DB write (OPTIMIZED - non-blocking)
        queue_call_log(call_sid, agent_id, lead_id, speech_result, ai_response, language, "processed")
        
        # Try to generate audio using agent's selected voice engine
        try:
            from app.services.tts_service import text_to_speech
            from app.core.config import settings
            import tempfile
            import os
            
            audio_url = None  # Initialize audio_url
            
            # Check cache first for quick responses
            cached_audio = get_cached_audio_url(ai_response, voice_engine, voice_id, language)
            if cached_audio:
                logger.info(f"⚡⚡ Using cached audio for AI response (skips TTS generation)")
                audio_url = cached_audio
                logger.info(f"Stage 3 (TTS generation): 0.00ms (cached)")
            else:
                # Check response cache for pre-generated audio
                response_cache_key = get_cached_response_key(ai_response, language)
                cached_response = get_cached_response(response_cache_key)
                if cached_response:
                    logger.info(f"⚡⚡ Using cached response (skips Llama + TTS)")
                    audio_url = cached_response
                    logger.info(f"Stage 3 (TTS generation): 0.00ms (cached)")
                else:
                    logger.info(f"🔊 Generating audio for AI response ({len(ai_response)} chars)")
                    
                    # Stage 3: TTS generation - PARALLEL for AI response + goodbye
                    tts_start = time.time()
                    logger.info(f"🔊 Generating TTS audio using {voice_engine} (parallel)...")
                    
                    # Define goodbye text
                    goodbye = "I'll call you back later. Thank you!" if language == "English" else "Main baad mein call karunga. Dhanyawad!"
                    
                    # Check if goodbye is already cached
                    cached_goodbye_url = get_cached_audio_url(goodbye, voice_engine, voice_id, language)
                    
                    # Generate both audios in parallel if goodbye not cached
                    if cached_goodbye_url:
                        logger.info(f"⚡ Goodbye already cached, generating only AI response")
                        audio_data = await text_to_speech(
                            text=ai_response,
                            engine=voice_engine,
                            voice_id=voice_id,
                            language=language
                        )
                        goodbye_audio = None  # Already cached
                    else:
                        logger.info(f"🚀 Generating AI response + goodbye in parallel")
                        # Run both TTS calls in parallel - saves ~200-400ms
                        audio_data, goodbye_audio = await asyncio.gather(
                            text_to_speech(
                                text=ai_response,
                                engine=voice_engine,
                                voice_id=voice_id,
                                language=language
                            ),
                            text_to_speech(
                                text=goodbye,
                                engine=voice_engine,
                                voice_id=voice_id,
                                language=language
                            ),
                            return_exceptions=True
                        )
                        
                        # Handle exceptions from parallel execution
                        if isinstance(audio_data, Exception):
                            logger.error(f"❌ AI response TTS failed: {audio_data}")
                            raise audio_data
                        if isinstance(goodbye_audio, Exception):
                            logger.warning(f"⚠️ Goodbye TTS failed: {goodbye_audio}, will use Twilio TTS")
                            goodbye_audio = None
                    
                    stage3_time = time.time() - tts_start
                    
                    logger.info(f"🔊 Audio data received: {len(audio_data) if audio_data else 0} bytes")
                    logger.info(f"⏱️ [LATENCY] Stage 3 - TTS generation (parallel): {stage3_time*1000:.2f}ms")
                    print(f"⏱️ [LATENCY] Stage 3 - TTS generation (parallel): {stage3_time*1000:.2f}ms")
                    
                    if audio_data and len(audio_data) > 1000:
                        # Save audio to static directory
                        static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../static")
                        static_dir = os.path.abspath(static_dir)
                        os.makedirs(static_dir, exist_ok=True)
                        
                        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                        temp_file.write(audio_data)
                        temp_file.close()
                        
                        audio_filename = os.path.basename(temp_file.name)
                        audio_url = f"{settings.APP_URL}/static/{audio_filename}?t={int(time.time())}"
                        
                        # Cache the audio URL
                        cache_audio_url(ai_response, voice_engine, voice_id, language, audio_url)
                        cache_response(response_cache_key, audio_url)
                        logger.info(f"✅ Generated {voice_engine} audio for AI response: {audio_url}")
                        
                        # Save goodbye audio if it was generated
                        if goodbye_audio and len(goodbye_audio) > 1000:
                            goodbye_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                            goodbye_temp.write(goodbye_audio)
                            goodbye_temp.close()
                            goodbye_url = f"{settings.APP_URL}/static/{os.path.basename(goodbye_temp.name)}"
                            cache_audio_url(goodbye, voice_engine, voice_id, language, goodbye_url)
                            cached_goodbye_url = goodbye_url
                            logger.info(f"✅ Generated goodbye audio in parallel: {goodbye_url}")
                    else:
                        logger.error(f"❌ {voice_engine} returned invalid audio size: {len(audio_data) if audio_data else 0} bytes")
                        raise Exception(f"{voice_engine} returned invalid audio")
            
            if audio_url:
                # Ensure static_dir is defined for goodbye audio generation
                static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../static")
                static_dir = os.path.abspath(static_dir)
                os.makedirs(static_dir, exist_ok=True)
                
                # Create TwiML response with audio playback
                response = VoiceResponse()
                response.play(audio_url)
                
                # Continue conversation
                response.pause(length=1)
                gather = response.gather(
                    input="speech",
                    timeout=15,
                    speech_timeout="auto",
                    action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
                    method="POST",
                    language=lang
                )
                
                # Fallback if no response - use cached goodbye (already generated in parallel above)
                goodbye = "I'll call you back later. Thank you!" if language == "English" else "Main baad mein call karunga. Dhanyawad!"
                
                # Check cache for goodbye (should be cached from parallel generation above)
                if 'cached_goodbye_url' not in locals():
                    cached_goodbye_url = get_cached_audio_url(goodbye, voice_engine, voice_id, language)
                
                if cached_goodbye_url:
                    logger.info(f"⚡ Using cached/parallel-generated goodbye audio")
                    response.play(cached_goodbye_url)
                else:
                    # Fallback to Twilio TTS if parallel generation failed
                    logger.warning(f"⚠️ No cached goodbye, using Twilio TTS")
                    response.say(goodbye, voice=voice, language=lang)
                
                response.hangup()
                
                total_time = time.time() - start_time
                logger.info(f"✅ Using {voice_engine} TTS successfully for gather response")
                logger.info(f"═══════════════════════════════════════════════════════════")
                logger.info(f"⏱️ TOTAL LATENCY: {total_time*1000:.2f}ms")
                logger.info(f"   Stage 1 (DB queries): {stage1_time*1000:.2f}ms")
                logger.info(f"   Stage 2 (AI response): {stage2_time*1000:.2f}ms")
                logger.info(f"   Stage 3 (TTS generation): {stage3_time*1000:.2f}ms")
                logger.info(f"═══════════════════════════════════════════════════════════")
                print(f"\n⏱️ ═══════════════ LATENCY SUMMARY ═══════════════")
                print(f"⏱️ TOTAL: {total_time*1000:.2f}ms")
                print(f"⏱️   Stage 1 (DB): {stage1_time*1000:.2f}ms")
                print(f"⏱️   Stage 2 (AI): {stage2_time*1000:.2f}ms")
                print(f"⏱️   Stage 3 (TTS): {stage3_time*1000:.2f}ms")
                print(f"⏱️ ═══════════════════════════════════════════════\n")
                return str(response)
            else:
                logger.error(f"❌ No audio URL generated")
                raise Exception(f"Failed to generate audio URL")
                
        except Exception as tts_error:
            logger.error(f"❌ {voice_engine} TTS failed with error: {tts_error}")
            import traceback
            traceback.print_exc()
            logger.warning(f"⚠️ Falling back to Twilio TTS")
        
        # Fallback to Twilio TTS
        response = VoiceResponse()
        response.say(ai_response, voice=voice, language=lang)
        
        # Continue conversation
        response.pause(length=1)
        gather = response.gather(
            input="speech",
            timeout=15,
            speech_timeout="auto",
            action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
            method="POST",
            language=lang
        )
        
        # Fallback if no response
        goodbye = "I'll call you back later. Thank you!" if language == "English" else "Main baad mein call karunga. Dhanyawad!"
        response.say(goodbye, voice=voice, language=lang)
        response.hangup()
        
        total_time = time.time() - start_time
        logger.info(f"⏱️ [LATENCY] Total (Twilio TTS fallback): {total_time*1000:.2f}ms")
        
        return str(response)
        
    except Exception as e:
        logger.error(f"CRITICAL ERROR in handle_realtime_gather: {e}")
        import traceback
        traceback.print_exc()
        
        # Safe fallback
        response = VoiceResponse()
        response.say("Sorry, technical issue. We will call you back.", voice="Polly.Aditi", language="hi-IN")
        response.hangup()
        return str(response)


def parse_script_sections(script: str) -> Dict[str, str]:
    """Parse the structured script into sections"""
    sections = {}
    current_section = None
    current_content = []
    
    lines = script.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check for section headers
        upper_line = line.upper()
        section_found = None
        
        for section_name in ['OPENING:', 'INTRODUCTION:', 'VALUE PROPOSITION:', 'OBJECTION HANDLING:', 'CLOSING OPTIONS:', 'FALLBACK RESPONSES:']:
            if upper_line.startswith(section_name):
                section_found = section_name[:-1]  # Remove the colon
                break
        
        # Check for old format: "// Comment" headers
        if not section_found and line.startswith("//"):
            comment = line[2:].strip().upper()
            comment_mapping = {
                "GREETING": "OPENING",
                "CONTEXT": "INTRODUCTION", 
                "OFFER": "VALUE PROPOSITION",
                "INTEREST CHECK": "VALUE PROPOSITION",
                "OBJECTION HANDLER": "OBJECTION HANDLING",
                "OBJECTION HANDLING": "OBJECTION HANDLING",
                "CLOSING": "CLOSING OPTIONS",
                "FALLBACK": "FALLBACK RESPONSES"
            }
            
            if comment in comment_mapping:
                section_found = comment_mapping[comment]
        
        if section_found:
            # Save previous section
            if current_section and current_content:
                sections[current_section] = '\n'.join(current_content).strip()
            
            # Start new section
            current_section = section_found
            current_content = []
            
            # Get content after the section header
            if ":" in line and not line.startswith("//"):
                content_after_header = line[line.index(":") + 1:].strip()
                if content_after_header:
                    current_content.append(content_after_header)
        else:
            # Add content to current section
            if current_section and not line.startswith("//"):
                clean_line = line.lstrip('- ').strip()
                if clean_line:
                    current_content.append(clean_line)
    
    # Save the last section
    if current_section and current_content:
        sections[current_section] = '\n'.join(current_content).strip()
    
    return sections

def generate_script_based_response(script: str, user_input: str, language: str, business_name: str, conversation_step: int = 1) -> str:
    """Generate response based on script when Llama API fails"""
    try:
        # Parse script sections
        sections = parse_script_sections(script)
        
        # Determine what user is asking about
        user_lower = user_input.lower()
        
        # User provides contact preference
        if any(word in user_lower for word in ["whatsapp", "email", "phone", "call", "message"]):
            if language == "English":
                return "Perfect! Thank you. Our team will reach out to you via your preferred method within 24 hours. Have a great day!"
            else:
                return "Perfect! Dhanyawad. Hamare team aapko aapke preferred method se 24 ghante mein contact karegi. Aapka din shubh ho!"
        
        # Greetings (Step 1)
        if any(word in user_lower for word in ["hello", "hi", "namaste", "how are you"]) and conversation_step == 1:
            if language == "English":
                return f"I'm doing great, thank you! I'm calling from {business_name} with a special offer for you."
            else:
                return f"Main bilkul theek hun, dhanyawad! Main {business_name} se bol raha hun aur aapke liye ek special offer hai."
        
        # Questions about offer (Step 2)
        if any(word in user_lower for word in ["what", "offer", "deal", "kya", "offer"]) and conversation_step <= 2:
            value_prop = sections.get("VALUE PROPOSITION", "")
            if value_prop:
                return value_prop[:200]  # Limit length
            else:
                if language == "English":
                    return f"We have a special limited-time offer for you. Would you like to hear more details?"
                else:
                    return f"Humare paas aapke liye ek special limited-time offer hai. Kya aap details sunna chahenge?"
        
        # Positive responses - progress through script
        if any(word in user_lower for word in ["yes", "yeah", "ok", "okay", "sure", "haan", "theek", "good", "great"]):
            # Progress based on conversation step
            if conversation_step == 1:
                # First positive response - give introduction
                intro = sections.get("INTRODUCTION", "")
                if intro:
                    return intro[:200]
            elif conversation_step == 2:
                # Second positive response - give value proposition
                value_prop = sections.get("VALUE PROPOSITION", "")
                if value_prop:
                    return value_prop[:200]
            elif conversation_step == 3:
                # Third positive response - try to close
                closing = sections.get("CLOSING OPTIONS", "")
                if closing:
                    lines = closing.split('\n')
                    for line in lines:
                        if line.strip() and line.strip().startswith('-'):
                            return line.strip()[1:].strip()[:200]
                
                if language == "English":
                    return "Great! Would you like to proceed with this offer? I can help you get started right away."
                else:
                    return "Bahut accha! Kya aap is offer ke saath aage badhna chahenge? Main aapki madad kar sakta hun."
            else:
                # Step 4+ - User is very interested, rotate through different closing approaches
                step_mod = conversation_step % 3  # Rotate through 3 different responses
                
                if step_mod == 0:
                    if language == "English":
                        return "Excellent! Let me get your details. What's the best way to reach you - phone, WhatsApp, or email?"
                    else:
                        return "Bahut badhiya! Main aapki details le leta hun. Aapko kaise contact karna best rahega - phone, WhatsApp, ya email?"
                elif step_mod == 1:
                    if language == "English":
                        return "Great! I'll connect you with our team right now to complete this. They'll help you with the next steps. One moment please."
                    else:
                        return "Bahut accha! Main aapko abhi hamare team se connect kar deta hun yeh complete karne ke liye. Woh aapko next steps mein madad karenge. Ek minute."
                else:
                    if language == "English":
                        return "Perfect! Thank you for your interest. Someone from our team will contact you within 24 hours to finalize everything. Have a great day!"
                    else:
                        return "Perfect! Aapke interest ke liye dhanyawad. Hamare team se koi aapko 24 ghante mein contact karega sab finalize karne ke liye. Aapka din shubh ho!"
        
        # Questions or concerns - use objection handling
        if any(word in user_lower for word in ["how", "when", "where", "price", "cost", "kaise", "kab", "kahan", "kitna", "why", "kyun"]):
            objections = sections.get("OBJECTION HANDLING", "")
            if objections:
                # Get first objection response
                lines = objections.split('\n')
                for line in lines:
                    clean_line = line.strip()
                    if clean_line and clean_line.startswith('-'):
                        return clean_line[1:].strip()[:200]
            
            if language == "English":
                return "That's a great question! This offer is specially designed for valued customers like you. It's a limited time opportunity. Would you like to know more?"
            else:
                return "Bahut accha sawal! Yeh offer aap jaise valued customers ke liye specially design kiya gaya hai. Yeh limited time opportunity hai. Kya aap aur jaanna chahenge?"
        
        # "What next" or "then what" - move to next step
        if any(phrase in user_lower for phrase in ["what next", "then what", "what do i do", "what should i do", "how to proceed", "next step", "aage", "phir", "kaise"]):
            if conversation_step <= 2:
                # Give value proposition
                value_prop = sections.get("VALUE PROPOSITION", "")
                if value_prop:
                    return value_prop[:200]
                
                if language == "English":
                    return "The next step is to take advantage of this limited-time offer. It's a great deal that won't last long."
                else:
                    return "Agle step mein aap is limited-time offer ka fayda utha sakte hain. Yeh bahut accha deal hai jo jyada time tak nahi rahega."
            elif conversation_step == 3:
                # Give closing
                closing = sections.get("CLOSING OPTIONS", "")
                if closing:
                    lines = closing.split('\n')
                    for line in lines:
                        if line.strip() and line.strip().startswith('-'):
                            return line.strip()[1:].strip()[:200]
                
                if language == "English":
                    return "The next step is simple - just confirm if you'd like to proceed, and I'll help you get started with this offer right away."
                else:
                    return "Agle step bahut simple hai - bas confirm karein ki aap aage badhna chahte hain, aur main aapko is offer ke saath start karne mein madad karunga."
            else:
                # Step 4+ - Rotate through final actions
                step_mod = conversation_step % 3
                
                if step_mod == 0:
                    if language == "English":
                        return "I'll note down your interest and our team will reach out to you shortly. Is there anything else you'd like to know about this offer?"
                    else:
                        return "Main aapki interest note kar leta hun aur hamare team aapko jaldi contact karegi. Kya aap is offer ke baare mein aur kuch jaanna chahte hain?"
                elif step_mod == 1:
                    if language == "English":
                        return "Let me transfer you to our sales team right now. They'll help you complete the process. Please hold for a moment."
                    else:
                        return "Main aapko abhi hamare sales team se transfer kar deta hun. Woh aapko process complete karne mein madad karenge. Thoda wait karein."
                else:
                    if language == "English":
                        return "Thank you so much for your time and interest! We'll be in touch very soon. Have a wonderful day!"
                    else:
                        return "Aapke time aur interest ke liye bahut bahut dhanyawad! Hum jaldi contact karenge. Aapka din bahut accha ho!"
        
        # Default response based on conversation step
        if conversation_step == 1:
            intro = sections.get("INTRODUCTION", "")
            if intro:
                return intro[:200]
            
            if language == "English":
                return f"Thank you for your time. We at {business_name} have a special offer for you today. Would you like to hear about it?"
            else:
                return f"Aapke time ke liye dhanyawad. Hum {business_name} mein aapke liye aaj ek special offer lekar aaye hain. Kya aap iske baare mein sunna chahenge?"
        
        elif conversation_step == 2:
            value_prop = sections.get("VALUE PROPOSITION", "")
            if value_prop:
                return value_prop[:200]
            
            if language == "English":
                return "This is a limited-time special offer designed just for valued customers like you. Would you like to know more?"
            else:
                return "Yeh ek limited-time special offer hai jo aap jaise valued customers ke liye design kiya gaya hai. Kya aap aur jaanna chahenge?"
        
        elif conversation_step == 3:
            closing = sections.get("CLOSING OPTIONS", "")
            if closing:
                lines = closing.split('\n')
                for line in lines:
                    if line.strip() and line.strip().startswith('-'):
                        return line.strip()[1:].strip()[:200]
            
            if language == "English":
                return "So, would you like to take advantage of this offer? I can help you get started right now."
            else:
                return "Toh, kya aap is offer ka fayda uthana chahenge? Main aapko abhi start karne mein madad kar sakta hun."
        
        else:
            # Step 4+ - Rotate through different closing approaches
            step_mod = conversation_step % 4  # Rotate through 4 different responses
            
            if step_mod == 0:
                if language == "English":
                    return "This is a limited-time offer. Would you like me to reserve this for you right now?"
                else:
                    return "Yeh limited-time offer hai. Kya main ise aapke liye abhi reserve kar dun?"
            elif step_mod == 1:
                if language == "English":
                    return "Many customers have already taken advantage of this. Shall I help you get started?"
                else:
                    return "Bahut saare customers already is offer ka fayda utha chuke hain. Kya main aapko start karne mein madad karun?"
            elif step_mod == 2:
                if language == "English":
                    return "Thank you for your interest! Our team will contact you soon to finalize everything. Have a great day!"
                else:
                    return "Aapke interest ke liye dhanyawad! Hamare team aapko jaldi contact karegi sab finalize karne ke liye. Aapka din shubh ho!"
            else:
                if language == "English":
                    return "I appreciate your time. We'll follow up with you shortly. Is there anything else I can help you with?"
                else:
                    return "Aapke time ke liye shukriya. Hum aapse jaldi follow up karenge. Kya main aur kisi cheez mein aapki madad kar sakta hun?"
        
        # Final fallback
        if language == "English":
            return f"Thank you for your time. We at {business_name} have a special offer for you today. Would you like to hear more?"
        else:
            return f"Aapke time ke liye dhanyawad. Hum {business_name} mein aapke liye aaj ek special offer lekar aaye hain. Kya aap aur sunna chahenge?"
    
    except Exception as e:
        logger.error(f"Error generating script-based response: {e}")
        if language == "English":
            return "Let me tell you about our special offer for you today."
        else:
            return "Main aapko aaj ke special offer ke baare mein batata hun."