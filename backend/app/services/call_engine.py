from openai import AsyncOpenAI
from app.core.config import settings
from app.core.database import get_sync_db
from app.services.byom_voice_service import byom_voice_service
import httpx
import logging
from datetime import datetime
import time

logger = logging.getLogger(__name__)

# Import unified_service for AI responses
try:
    from app.services.unified_realtime_service import unified_service
except ImportError:
    logger.warning("unified_realtime_service not available, using byom_voice_service")
    unified_service = byom_voice_service

# Use Unified GPT Realtime Mini Service for call responses
# Response cache for faster replies
_ai_response_cache = {}
_cache_ttl = 1800  # 30 minutes TTL
_cache_timestamps = {}  # Track when each cache entry was created

async def get_ai_response(
    script: str, conversation_history: list,
    user_input: str, language: str = "English"
) -> str:
    """Get AI response during live call using Unified GPT Realtime Mini Service."""
    start_time = time.time()
    stage1_time = 0
    stage2_time = 0
    stage3_time = 0
    
    # Clean old cache entries periodically
    current_time = datetime.utcnow().timestamp()
    if len(_cache_timestamps) > 100:  # Clean if too many entries
        _clean_cache(current_time)
    
    # Check cache first for instant response
    cache_key = f"ai_{script[:50]}_{user_input[:50]}_{language}"
    if cache_key in _ai_response_cache:
        logger.info(f"⚡⚡ Using cached AI response")
        total_time = time.time() - start_time
        logger.info(f"AI response latency - Stage 1 (DB): 0.00ms, Stage 2 (AI): 0.00ms, Stage 3 (TTS): 0.00ms, Total: {total_time*1000:.2f}ms")
        return _ai_response_cache[cache_key]
    
    system_prompt = f"""You are a friendly and professional sales agent on a live phone call.

CRITICAL LANGUAGE REQUIREMENT:
- You MUST respond ONLY in {language} language
- If {language} is "English": Use ONLY English words and phrases
- If {language} is "Hindi": Use ONLY Hindi words and phrases  
- If {language} is "Hinglish": Mix Hindi and English naturally

YOUR SCRIPT (use this as your conversation guide):
{script}

IMPORTANT RULES:
1. Keep responses SHORT — maximum 25-30 words
2. Sound natural and conversational, NOT robotic
3. GREETINGS: If the customer says hello/hi/namaste/how are you etc., respond warmly first, then continue the conversation. Example: "Hi! I'm doing well, thanks for asking! So, [continue]."
4. SCRIPT ADHERENCE: Follow the script as your primary guide for the conversation flow
5. OFF-SCRIPT QUESTIONS: If the customer asks something not in the script but related to the business, answer helpfully. If you don't know, say politely: "That's a great question! I don't have that detail right now, but our team can help."
6. NEVER ignore what the customer said — always acknowledge their input first
7. Ask ONE simple question at a time
8. Respond ONLY in {language}

Current customer input: "{user_input}" """

    messages = [
        {"role": "system", "content": system_prompt},
        *conversation_history,
        {"role": "user", "content": user_input},
    ]
    
    try:
        # Stage 2: AI response generation
        ai_start = time.time()
        # Use unified service for text generation
        ai_response = await unified_service.generate_text(messages, temperature=0.7)
        stage2_time = time.time() - ai_start
        
        # Truncate if too long (max 80 tokens ~ 60-80 words)
        words = ai_response.split()
        if len(words) > 30:
            ai_response = ' '.join(words[:30]) + "..."
        
        logger.info(f"AI response generated: {ai_response}")
        logger.info(f"Stage 2 (AI response): {stage2_time*1000:.2f}ms")
        
        # Cache the response
        _ai_response_cache[cache_key] = ai_response.strip()
        _cache_timestamps[cache_key] = current_time
        
        total_time = time.time() - start_time
        logger.info(f"AI response latency - Stage 1 (DB): 0.00ms, Stage 2 (AI): {stage2_time*1000:.2f}ms, Stage 3 (TTS): 0.00ms, Total: {total_time*1000:.2f}ms")
        return ai_response.strip()
                
    except Exception as e:
        logger.error(f"AI response failed: {str(e)}")
        fallback = get_fallback_response(user_input, language)
        _ai_response_cache[cache_key] = fallback
        _cache_timestamps[cache_key] = current_time
        
        total_time = time.time() - start_time
        logger.info(f"AI response latency - Stage 1 (DB): 0.00ms, Stage 2 (AI): {stage2_time*1000:.2f}ms, Stage 3 (TTS): 0.00ms, Total: {total_time*1000:.2f}ms")
        return fallback

def _clean_cache(current_time: float):
    """Remove expired cache entries"""
    expired_keys = [
        key for key, timestamp in _cache_timestamps.items()
        if current_time - timestamp > _cache_ttl
    ]
    for key in expired_keys:
        del _ai_response_cache[key]
        del _cache_timestamps[key]
    logger.info(f"🧹 Cleaned {len(expired_keys)} expired cache entries")

def cleanup_ai_cache():
    """Public function to cleanup cache"""
    current_time = datetime.utcnow().timestamp()
    _clean_cache(current_time)

def get_cached_ai_response(script: str, user_input: str, language: str = "English") -> str:
    """Get cached AI response if exists"""
    cache_key = f"ai_{script[:50]}_{user_input[:50]}_{language}"
    return _ai_response_cache.get(cache_key)

def cleanup_ai_cache_v2():
    """Public function to cleanup cache (v2)"""
    current_time = datetime.utcnow().timestamp()
    expired_keys = [
        key for key, timestamp in _cache_timestamps.items()
        if current_time - timestamp > _cache_ttl
    ]
    for key in expired_keys:
        del _ai_response_cache[key]
        del _cache_timestamps[key]
    logger.info(f"🧹 Cleaned {len(expired_keys)} expired cache entries (v2)")

def cleanup_all_caches():
    """Public function to cleanup all caches"""
    cleanup_ai_cache_v2()
    try:
        from app.services.twilio_realtime_service import cleanup_audio_cache_v2, cleanup_response_cache_v2
        cleanup_audio_cache_v2()
        cleanup_response_cache_v2()
    except ImportError:
        logger.warning("Cache cleanup functions not available")
    try:
        from app.services.user_initiated_whatsapp_service import cleanup_whatsapp_cache_v2
        cleanup_whatsapp_cache_v2()
    except ImportError:
        logger.warning("WhatsApp cache cleanup not available")

def get_fallback_response(user_input: str, language: str) -> str:
    """Fallback responses when AI fails."""
    user_lower = user_input.lower()
    
    if language == "Hindi":
        if any(word in user_lower for word in ["haan", "yes", "interested", "chahiye"]):
            return "Accha! Kya main aapka number confirm kar sakti hun?"
        elif any(word in user_lower for word in ["nahi", "no", "busy"]):
            return "Koi baat nahi. Baad mein call karungi. Dhanyawad!"
        else:
            return "Samjha. Kya aap interested hain?"
    else:  # Hinglish/English
        if any(word in user_lower for word in ["haan", "yes", "interested", "chahiye"]):
            return "Great! Kya main aapka number confirm kar sakti hun?"
        elif any(word in user_lower for word in ["nahi", "no", "busy"]):
            return "No problem. Baad mein call karungi. Thank you!"
        else:
            return "Samjha. Kya aap interested hain is offer mein?"

def detect_outcome(text: str) -> str:
    """Classify call outcome from conversation."""
    t = text.lower()
    
    # Handle common STT errors
    t = t.replace("conform", "confirm")  # Common STT error
    t = t.replace("want to", "interested")  # "I want to" = interested
    
    print(f"🔍 OUTCOME DETECTION - Input: '{text}'")
    print(f"🔍 OUTCOME DETECTION - Processed: '{t}'")
    
    if any(w in t for w in ["haan","yes","interested","chahiye","book","confirm","zaroor","bilkul","yeah","want","order","purchase","buy"]):
        print(f"✅ OUTCOME DETECTED: interested")
        return "interested"
    if any(w in t for w in ["nahi","no","not","busy","baad mein","later","call back","kal"]):
        if any(w in t for w in ["baad","later","kal","callback","call back"]):
            print(f"✅ OUTCOME DETECTED: callback")
            return "callback"
        print(f"✅ OUTCOME DETECTED: not_interested")
        return "not_interested"
    
    print(f"⚠️ OUTCOME DETECTED: no_answer (no keywords matched)")
    return "no_answer"