"""
User-Initiated WhatsApp Service (Azure ACS only — no Twilio).

Flow:
  User sends first message  →  handle_user_first_message()
                                 opens 24-hr window, sends personalized welcome
  User replies within 24h   →  handle_user_reply()
                                 keyword routing → GPT fallback
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from app.services.azure_whatsapp_service import azure_whatsapp_service
from app.core.config import settings

logger = logging.getLogger(__name__)


class UserInitiatedWhatsAppService:

    def __init__(self):
        self.azure = azure_whatsapp_service
        self.business_number = getattr(settings, "AZURE_WHATSAPP_PHONE_NUMBER_ID", "+15557375794")
        logger.info("✅ UserInitiatedWhatsAppService ready")

    # ── phone helper ──────────────────────────────────────────────────────────

    @staticmethod
    def _e164(phone: str) -> str:
        """Return phone with leading + for ACS send calls."""
        phone = str(phone).replace("whatsapp:", "").strip()
        if not phone.startswith("+"):
            phone = f"+{phone}"
        return phone

    @staticmethod
    def _bare(phone: str) -> str:
        """Return phone WITHOUT + for DB lookups (stored without +)."""
        return str(phone).replace("whatsapp:", "").replace("+", "").strip()

    # ── public API ────────────────────────────────────────────────────────────

    # Response cache for WhatsApp replies
    _whatsapp_cache = {}
    _whatsapp_cache_timestamps = {}
    _welcome_cache = {}
    _welcome_cache_timestamps = {}
    _keyword_cache = {}
    _keyword_cache_timestamps = {}
    _cache_ttl = 1800  # 30 minutes TTL

    def _clean_whatsapp_cache(self):
        """Remove old cache entries"""
        current_time = datetime.utcnow().timestamp()
        expired_keys = [
            key for key, timestamp in self._whatsapp_cache_timestamps.items()
            if current_time - timestamp > self._cache_ttl
        ]
        for key in expired_keys:
            del self._whatsapp_cache[key]
            del self._whatsapp_cache_timestamps[key]
        if expired_keys:
            logger.info(f"🧹 Cleaned {len(expired_keys)} expired WhatsApp cache entries")

    def _clean_welcome_cache(self):
        """Remove old welcome cache entries"""
        current_time = datetime.utcnow().timestamp()
        expired_keys = [
            key for key, timestamp in self._welcome_cache_timestamps.items()
            if current_time - timestamp > self._cache_ttl
        ]
        for key in expired_keys:
            del self._welcome_cache[key]
            del self._welcome_cache_timestamps[key]
        if expired_keys:
            logger.info(f"🧹 Cleaned {len(expired_keys)} expired welcome cache entries")

    def _clean_keyword_cache(self):
        """Remove old keyword cache entries"""
        current_time = datetime.utcnow().timestamp()
        expired_keys = [
            key for key, timestamp in self._keyword_cache_timestamps.items()
            if current_time - timestamp > self._cache_ttl
        ]
        for key in expired_keys:
            del self._keyword_cache[key]
            del self._keyword_cache_timestamps[key]
        if expired_keys:
            logger.info(f"🧹 Cleaned {len(expired_keys)} expired keyword cache entries")

def cleanup_whatsapp_cache():
    """Public function to cleanup WhatsApp cache"""
    from app.services.user_initiated_whatsapp_service import user_initiated_whatsapp_service
    user_initiated_whatsapp_service._clean_whatsapp_cache()
    user_initiated_whatsapp_service._clean_welcome_cache()
    user_initiated_whatsapp_service._clean_keyword_cache()

def get_cached_whatsapp_response(key: str) -> str:
    """Get cached WhatsApp response if exists"""
    return user_initiated_whatsapp_service._whatsapp_cache.get(key)

def cleanup_whatsapp_cache_v2():
    """Public function to cleanup WhatsApp cache (v2)"""
    from app.services.user_initiated_whatsapp_service import user_initiated_whatsapp_service
    current_time = datetime.utcnow().timestamp()
    
    expired_keys = [
        key for key, timestamp in user_initiated_whatsapp_service._whatsapp_cache_timestamps.items()
        if current_time - timestamp > user_initiated_whatsapp_service._cache_ttl
    ]
    for key in expired_keys:
        del user_initiated_whatsapp_service._whatsapp_cache[key]
        del user_initiated_whatsapp_service._whatsapp_cache_timestamps[key]
    if expired_keys:
        logger.info(f"🧹 Cleaned {len(expired_keys)} expired WhatsApp cache entries (v2)")
    
    expired_keys = [
        key for key, timestamp in user_initiated_whatsapp_service._welcome_cache_timestamps.items()
        if current_time - timestamp > user_initiated_whatsapp_service._cache_ttl
    ]
    for key in expired_keys:
        del user_initiated_whatsapp_service._welcome_cache[key]
        del user_initiated_whatsapp_service._welcome_cache_timestamps[key]
    if expired_keys:
        logger.info(f"🧹 Cleaned {len(expired_keys)} expired welcome cache entries (v2)")
    
    expired_keys = [
        key for key, timestamp in user_initiated_whatsapp_service._keyword_cache_timestamps.items()
        if current_time - timestamp > user_initiated_whatsapp_service._cache_ttl
    ]
    for key in expired_keys:
        del user_initiated_whatsapp_service._keyword_cache[key]
        del user_initiated_whatsapp_service._keyword_cache_timestamps[key]
    if expired_keys:
        logger.info(f"🧹 Cleaned {len(expired_keys)} expired keyword cache entries (v2)")

def cleanup_all_caches():
    """Public function to cleanup all caches"""
    cleanup_ai_cache_v2()
    cleanup_whatsapp_cache_v2()
    cleanup_audio_cache_v2()
    cleanup_response_cache_v2()

def cleanup_all_caches():
    """Public function to cleanup all caches"""
    cleanup_ai_cache_v2()
    cleanup_whatsapp_cache_v2()
    cleanup_audio_cache_v2()
    cleanup_response_cache_v2()

    async def handle_user_first_message(
        self, user_phone: str, user_message: str, db
    ) -> Dict[str, Any]:
        """
        Called when a user sends their FIRST message (no active window yet).
        Opens the 24-hr conversation window and sends a welcome reply.
        """
        logger.info(f"📱 First message from {user_phone}: '{user_message}'")
        bare  = self._bare(user_phone)
        e164  = self._e164(user_phone)

        lead = await db.leads.find_one({"phone": bare}) if db else None

        if not lead:
            # Unknown user — send generic welcome
            result = await self._send_welcome(e164, "there")
        else:
            lead_name     = lead.get("name", "there")
            agent_id      = lead.get("agent_id")
            agent         = await db.agents.find_one({"agent_id": agent_id}) if agent_id and db else None
            business_name = await self._get_business_name(lead, db)
            result        = await self._send_personalized_welcome(e164, lead_name, business_name, lead, agent)

            if db and result.get("success"):
                await db.leads.update_one(
                    {"_id": lead["_id"]},
                    {"$set": {
                        "whatsapp_conversation_started":   True,
                        "whatsapp_conversation_start_time": datetime.utcnow(),
                        "whatsapp_conversation_expires":    datetime.utcnow() + timedelta(hours=24),
                        "whatsapp_user_initiated":          True,
                        "whatsapp_first_message":           user_message,
                        "whatsapp_business_responded":      True,
                    }},
                )
        return result

    async def handle_user_reply(
        self, user_phone: str, user_message: str, db
    ) -> Dict[str, Any]:
        """
        Called for every message within an active 24-hr window.
        Keyword routing first; falls back to a generic helpful reply.
        """
        import time
        start_time = time.time()
        stage1_time = 0
        stage2_time = 0
        stage3_time = 0
        
        logger.info(f"💬 Reply from {user_phone}: '{user_message}'")
        bare = self._bare(user_phone)
        e164 = self._e164(user_phone)

        # Stage 1: DB lookup
        db_start = time.time()
        lead = await db.leads.find_one({"phone": bare}) if db else None
        stage1_time += time.time() - db_start

        # If no lead found, still respond helpfully
        if not lead:
            result = await self._unknown_user_reply(e164, user_message)
            total_time = time.time() - start_time
            logger.info(f"WhatsApp latency - Stage 1 (DB): {stage1_time*1000:.2f}ms, Stage 2 (AI): 0.00ms, Stage 3 (TTS): 0.00ms, Total: {total_time*1000:.2f}ms")
            return result

        # Keyword routing
        kw = user_message.lower().strip()

        # Check cache first for instant response
        cache_key = f"reply_{kw}"
        cached_response = self._whatsapp_cache.get(cache_key)
        if cached_response:
            logger.info(f"⚡⚡ Using cached WhatsApp response for: '{kw}'")
            total_time = time.time() - start_time
            logger.info(f"WhatsApp latency - Stage 1 (DB): {stage1_time*1000:.2f}ms, Stage 2 (AI): 0.00ms, Stage 3 (TTS): 0.00ms, Total: {total_time*1000:.2f}ms")
            return cached_response

        # Stage 2: Keyword handler (no AI for keywords)
        handler_start = time.time()
        if kw in {"call me", "call", "callback", "call kr", "call karo"}:
            result = await self._handle_call_request(e164, lead, db)
        elif kw in {"yes", "haan", "ha", "interested", "course", "courses", "batao"}:
            result = await self._handle_course_interest(e164, lead, db)
        elif kw in {"price", "fees", "cost", "pricing", "kitna", "rate"}:
            result = await self._handle_pricing(e164)
        elif kw in {"schedule", "appointment", "meeting", "time", "slot"}:
            result = await self._handle_schedule(e164)
        else:
            result = await self._handle_general(e164, user_message)
        stage2_time = time.time() - handler_start

        # Cache the response for future use
        self._whatsapp_cache[cache_key] = result
        self._whatsapp_cache_timestamps[cache_key] = datetime.utcnow().timestamp()
        logger.info(f"📦 Cached WhatsApp response for: '{kw}'")

        total_time = time.time() - start_time
        logger.info(f"WhatsApp latency - Stage 1 (DB): {stage1_time*1000:.2f}ms, Stage 2 (Handler): {stage2_time*1000:.2f}ms, Stage 3 (TTS): {stage3_time*1000:.2f}ms, Total: {total_time*1000:.2f}ms")

        return result

    # ── welcome messages ──────────────────────────────────────────────────────

    # Cache for welcome messages
    _welcome_cache = {}
    _welcome_cache_timestamps = {}

    def _clean_welcome_cache(self):
        """Remove old welcome cache entries"""
        current_time = datetime.utcnow().timestamp()
        expired_keys = [
            key for key, timestamp in self._welcome_cache_timestamps.items()
            if current_time - timestamp > self._cache_ttl
        ]
        for key in expired_keys:
            del self._welcome_cache[key]
            del self._welcome_cache_timestamps[key]
        if expired_keys:
            logger.info(f"🧹 Cleaned {len(expired_keys)} expired welcome cache entries")

    async def _send_welcome(self, e164: str, name: str) -> Dict[str, Any]:
        msg = (
            f"Hello {name}! 👋\n\n"
            "Thanks for messaging us!\n\n"
            "Reply:\n"
            "• *COURSES* — course details\n"
            "• *FEES* — pricing\n"
            "• *CALL ME* — we'll call you back\n\n"
            "How can we help? 🚀"
        )
        return await self.azure.send_text_message(e164, msg)

    async def _send_personalized_welcome(
        self, e164: str, name: str, business: str, lead: dict, agent
    ) -> Dict[str, Any]:
        call_tried = lead.get("status") in ("done", "calling") or lead.get("outcome") in ("no_answer", "voicemail")
        campaign   = agent.get("campaign_name", "our course") if agent else "our course"

        # Check cache first
        cache_key = f"welcome_{name}_{business}_{call_tried}"
        if cache_key in self._welcome_cache:
            logger.info(f"⚡⚡ Using cached welcome message")
            return self._welcome_cache[cache_key]

        if call_tried:
            msg = (
                f"Hello {name}! 👋\n\n"
                f"Thanks for messaging {business}!\n\n"
                f"We tried calling you about *{campaign}* but couldn't reach you — "
                f"glad you messaged us!\n\n"
                "Reply:\n"
                "• *YES* — course details\n"
                "• *FEES* — pricing info\n"
                "• *CALL ME* — immediate callback\n"
                "• *SCHEDULE* — book consultation\n\n"
                f"— Team {business} 🚀"
            )
        else:
            msg = (
                f"Hello {name}! 👋\n\n"
                f"Welcome to {business}!\n\n"
                f"We offer *{campaign}* with:\n"
                "📚 Expert training & certification\n"
                "💼 Job placement support\n"
                "💰 Special discounts\n\n"
                "Reply:\n"
                "• *COURSES* — details\n"
                "• *FEES* — pricing\n"
                "• *CALL ME* — personal consultation\n\n"
                f"— Team {business} 🚀"
            )
        
        result = await self.azure.send_text_message(e164, msg)
        self._welcome_cache[cache_key] = result
        self._welcome_cache_timestamps[cache_key] = datetime.utcnow().timestamp()
        return result

    # ── keyword handlers ──────────────────────────────────────────────────────

    # Cache for keyword responses
    _keyword_cache = {}
    _keyword_cache_timestamps = {}

    def _clean_keyword_cache(self):
        """Remove old keyword cache entries"""
        current_time = datetime.utcnow().timestamp()
        expired_keys = [
            key for key, timestamp in self._keyword_cache_timestamps.items()
            if current_time - timestamp > self._cache_ttl
        ]
        for key in expired_keys:
            del self._keyword_cache[key]
            del self._keyword_cache_timestamps[key]
        if expired_keys:
            logger.info(f"🧹 Cleaned {len(expired_keys)} expired keyword cache entries")

    async def _handle_call_request(self, e164: str, lead: dict, db) -> Dict[str, Any]:
        msg = (
            "Perfect! We'll call you back shortly 📞\n\n"
            "Please keep your phone ready — our team will call in ~5 minutes.\n\n"
            f"Calling from: {self.business_number}\n\n"
            "Talk soon! 🚀"
        )
        if db:
            await db.leads.update_one(
                {"_id": lead["_id"]},
                {"$set": {
                    "whatsapp_callback_requested": True,
                    "whatsapp_callback_time":      datetime.utcnow(),
                    "priority":                    "high",
                }},
            )
        return await self.azure.send_text_message(e164, msg)

    async def _handle_course_interest(self, e164: str, lead: dict, db) -> Dict[str, Any]:
        agent_id = lead.get("agent_id")
        agent    = await db.agents.find_one({"agent_id": agent_id}) if agent_id and db else None
        course   = agent.get("campaign_name", "Professional Course") if agent else "Professional Course"

        # Check cache first
        cache_key = f"course_{course}"
        if cache_key in self._keyword_cache:
            logger.info(f"⚡⚡ Using cached course response")
            return self._keyword_cache[cache_key]

        msg = (
            f"Great choice! Here's about *{course}*:\n\n"
            "📚 Hands-on training by industry experts\n"
            "🎓 Industry-recognised certificate\n"
            "💼 100% job placement support\n"
            "🔄 Lifetime access to materials\n\n"
            "Next steps:\n"
            "• *FEES* — pricing details\n"
            "• *CALL ME* — detailed discussion\n"
            "• *SCHEDULE* — book consultation\n\n"
            "Ready to start? 💪"
        )
        result = await self.azure.send_text_message(e164, msg)
        self._keyword_cache[cache_key] = result
        self._keyword_cache_timestamps[cache_key] = datetime.utcnow().timestamp()
        return result

    async def _handle_pricing(self, e164: str) -> Dict[str, Any]:
        msg = (
            "💰 *PRICING & OFFERS*\n\n"
            "🎯 Regular: ₹25,000\n"
            "🔥 Special: ₹18,000 *(save ₹7,000!)*\n\n"
            "💳 Payment options:\n"
            "• One-time: extra 5% off\n"
            "• EMI: from ₹3,000/month\n"
            "• Scholarship: up to 30% off\n\n"
            "⏰ Offer valid for 48 hrs!\n\n"
            "Reply *CALL ME* to discuss. 🚀"
        )
        return await self.azure.send_text_message(e164, msg)

    async def _handle_schedule(self, e164: str) -> Dict[str, Any]:
        msg = (
            "📅 *FREE CONSULTATION SLOTS*\n\n"
            "🕐 Morning: 10 AM – 12 PM\n"
            "🕑 Afternoon: 2 PM – 5 PM\n"
            "🕕 Evening: 6 PM – 8 PM\n\n"
            "Reply with your preferred slot:\n"
            "*MORNING* | *AFTERNOON* | *EVENING*\n\n"
            "Or reply *CALL ME* for an immediate call! 🚀"
        )
        return await self.azure.send_text_message(e164, msg)

    async def _handle_general(self, e164: str, user_message: str) -> Dict[str, Any]:
        msg = (
            "Thanks for your message! 😊\n\n"
            "Here's how I can help:\n"
            "• *COURSES* — course details\n"
            "• *FEES* — pricing\n"
            "• *CALL ME* — immediate callback\n"
            "• *SCHEDULE* — book consultation\n\n"
            "What would you like to know? 🚀"
        )
        return await self.azure.send_text_message(e164, msg)

    async def _unknown_user_reply(self, e164: str, user_message: str) -> Dict[str, Any]:
        msg = (
            "Hello! Thanks for messaging us 👋\n\n"
            "Reply:\n"
            "• *COURSES* — course info\n"
            "• *FEES* — pricing\n"
            "• *CALL ME* — callback request\n\n"
            "How can we help? 🚀"
        )
        return await self.azure.send_text_message(e164, msg)

    # ── helpers ───────────────────────────────────────────────────────────────

    async def _get_business_name(self, lead: dict, db) -> str:
        try:
            from bson import ObjectId
            user_id = lead.get("user_id")
            if user_id and db:
                uid  = ObjectId(user_id) if isinstance(user_id, str) and len(user_id) == 24 else user_id
                user = await db.users.find_one({"_id": uid})
                if user:
                    return user.get("business_name", "our business")
        except Exception:
            pass
        return "our business"

    def get_business_number(self) -> str:
        return self.business_number


# Global singleton
user_initiated_whatsapp_service = UserInitiatedWhatsAppService()