"""
BYOM (Bring Your Own Model) Voice Service
Uses Azure Voice Live API with Llama 3.3 70B as custom model
Handles STT, TTS, and conversation automatically
"""
import asyncio
import json
import logging
import websockets
import base64
import httpx
from typing import Optional, Dict, Any, List, AsyncIterator
from app.core.config import settings

# ── Persistent HTTP client (shared connection pool, no per-request TCP+TLS cost) ──
_AZURE_ENDPOINT = "https://kainskep-voice-agent.cognitiveservices.azure.com/openai/deployments/gpt-4o-mini/chat/completions?api-version=2025-01-01-preview"
_AZURE_API_KEY  = settings.AZURE_OPENAI_API_KEY or "OHXJisX2ibtAHWIQVusdMMAQADfODVHJqXOhl7GUj2Ck8Aqxs7rfJQQJ99CDACrIdLPXJ3w3AAAAACOG5fVO"
_AZURE_HEADERS  = {"Content-Type": "application/json", "api-key": _AZURE_API_KEY}

# One client for the whole process lifetime — reuses TCP connections
_http_client: httpx.AsyncClient | None = None

def _get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=3.0, read=30.0, write=10.0, pool=5.0),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )
    return _http_client

logger = logging.getLogger(__name__)

class BYOMVoiceService:
    """
    Voice service using Azure Voice Live API with BYOM (Llama 3.3 70B)
    """
    
    def __init__(self):
        # BYOM Configuration
        self.voice_live_resource = settings.AZURE_VOICE_LIVE_RESOURCE
        self.byom_mode = settings.BYOM_MODE
        self.byom_model = settings.BYOM_MODEL_DEPLOYMENT
        self.api_key = settings.AZURE_VOICE_LIVE_API_KEY
        self.api_version = settings.AZURE_VOICE_LIVE_API_VERSION
        
        # WebSocket connection
        self.ws = None
        self.is_connected = False
        
        logger.info(f"BYOM Voice Service initialized with {self.byom_mode}")
    
    def build_voice_live_url(self) -> str:
        """Build the Azure Voice Live WebSocket URL with BYOM profile"""
        base = f"wss://{self.voice_live_resource}.cognitiveservices.azure.com/voice-live/realtime"
        params = (
            f"?api-version={self.api_version}"
            f"&profile={self.byom_mode}"
            f"&model={self.byom_model}"
        )
        return base + params
    
    async def connect(self) -> bool:
        """Connect to Azure Voice Live API with BYOM"""
        try:
            url = self.build_voice_live_url()
            logger.info(f"🔗 Connecting to Voice Live API: {url[:80]}...")
            
            headers = {
                "api-key": self.api_key
            }
            
            self.ws = await websockets.connect(url, extra_headers=headers)
            self.is_connected = True
            
            logger.info("✅ Connected to Voice Live API with BYOM")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to connect to Voice Live API: {e}")
            self.is_connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from Voice Live API"""
        if self.ws:
            try:
                await self.ws.close()
                logger.info("Disconnected from Voice Live API")
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
        
        self.is_connected = False
        self.ws = None
    
    async def configure_session(self, system_prompt: str, voice: str = "en-US-AvaNeural"):
        """Configure the Voice Live session with system prompt and voice"""
        try:
            config_message = {
                "type": "session.update",
                "session": {
                    "modalities": ["text", "audio"],
                    "instructions": system_prompt,
                    "voice": voice,
                    "input_audio_format": "pcm16",
                    "output_audio_format": "pcm16",
                    "turn_detection": {
                        "type": "server_vad",
                        "threshold": 0.5,
                        "prefix_padding_ms": 300,
                        "silence_duration_ms": 500
                    }
                }
            }
            
            await self.ws.send(json.dumps(config_message))
            logger.info(f"✅ Session configured with voice: {voice}")
            
        except Exception as e:
            logger.error(f"❌ Error configuring session: {e}")
    
    async def send_audio(self, audio_data: bytes):
        """Send audio data to Voice Live API"""
        try:
            if not self.is_connected or not self.ws:
                logger.error("Not connected to Voice Live API")
                return
            
            # Encode audio as base64
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
            
            message = {
                "type": "input_audio_buffer.append",
                "audio": audio_base64
            }
            
            await self.ws.send(json.dumps(message))
            
        except Exception as e:
            logger.error(f"❌ Error sending audio: {e}")
    
    async def commit_audio(self):
        """Commit audio buffer and trigger response generation"""
        try:
            message = {
                "type": "input_audio_buffer.commit"
            }
            
            await self.ws.send(json.dumps(message))
            logger.info("✅ Audio buffer committed")
            
        except Exception as e:
            logger.error(f"❌ Error committing audio: {e}")
    
    async def listen_for_responses(self, callback):
        """Listen for responses from Voice Live API"""
        try:
            async for message in self.ws:
                data = json.loads(message)
                event_type = data.get("type")
                
                logger.info(f"📨 Received event: {event_type}")
                
                # Handle different event types
                if event_type == "response.audio.delta":
                    # Audio response chunk
                    audio_base64 = data.get("delta")
                    if audio_base64:
                        audio_bytes = base64.b64decode(audio_base64)
                        await callback("audio", audio_bytes)
                
                elif event_type == "response.audio_transcript.delta":
                    # Transcript of AI response
                    transcript = data.get("delta")
                    if transcript:
                        await callback("transcript", transcript)
                
                elif event_type == "conversation.item.input_audio_transcription.completed":
                    # User speech transcription
                    transcript = data.get("transcript")
                    if transcript:
                        await callback("user_speech", transcript)
                
                elif event_type == "response.done":
                    # Response completed
                    await callback("response_done", None)
                
                elif event_type == "error":
                    # Error occurred
                    error = data.get("error", {})
                    logger.error(f"❌ Voice Live API error: {error}")
                    await callback("error", error)
                
        except Exception as e:
            logger.error(f"❌ Error listening for responses: {e}")
    
    async def create_voice_conversation(self, script: str, language: str = "English") -> bool:
        """Create a voice conversation with the given script"""
        try:
            # Connect to Voice Live API
            if not await self.connect():
                return False
            
            # Determine voice based on language
            if language.lower() in ["hindi", "hi", "hinglish"]:
                voice = "hi-IN-SwaraNeural"
            else:
                voice = "en-US-AvaNeural"
            
            # Create system prompt from script
            system_prompt = f"""You are a professional sales representative making a phone call.

YOUR SCRIPT (use as a guide, respond naturally):
{script}

IMPORTANT INSTRUCTIONS:
1. Listen carefully to what the customer says
2. Answer their questions directly and naturally
3. If they ask "What's the offer?", explain the offer details from the script
4. If they ask "How are you?", respond naturally: "I'm doing great, thank you! How are you?"
5. Use the script as a guide but respond based on what customer actually says
6. Keep responses conversational and natural (2-3 sentences for phone calls)
7. NEVER say you are an AI - you are a human sales representative
8. Stay professional and helpful

Respond naturally to the customer's input."""
            
            # Configure session
            await self.configure_session(system_prompt, voice)
            
            logger.info("✅ Voice conversation created successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error creating voice conversation: {e}")
            return False
    
    async def generate_text_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 100,          # callers override this for scripts
    ) -> str:
        """
        Generate text response using GPT-4o-mini (persistent connection pool).
        """
        try:
            logger.info("🚀 Generating text with GPT-4o-mini")

            formatted_messages = [
                {"role": m.get("role", "user"), "content": m["content"]}
                for m in messages if m and m.get("content")
            ]

            payload = {
                "messages": formatted_messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "top_p": 0.9,
            }

            logger.info("📡 Calling GPT-4o-mini (reusing connection)...")
            client = _get_http_client()
            response = await client.post(_AZURE_ENDPOINT, headers=_AZURE_HEADERS, json=payload)

            logger.info(f"📡 Response status: {response.status_code}")

            if response.status_code == 200:
                text = response.json()["choices"][0]["message"]["content"]
                logger.info(f"✅ GPT-4o-mini response: {text[:100]}...")
                return text.strip()
            else:
                logger.error(f"❌ GPT-4o-mini API error: {response.status_code} - {response.text[:200]}")
                return self._get_fallback_response(messages)

        except Exception as e:
            logger.error(f"❌ Error generating text response: {e}")
            return self._get_fallback_response(messages)

    async def stream_text_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 700,
    ) -> AsyncIterator[str]:
        """
        Stream text tokens from GPT-4o-mini (SSE).
        Yields individual token strings as they arrive.
        """
        formatted_messages = [
            {"role": m.get("role", "user"), "content": m["content"]}
            for m in messages if m and m.get("content")
        ]

        payload = {
            "messages": formatted_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.9,
            "stream": True,
        }

        client = _get_http_client()
        async with client.stream("POST", _AZURE_ENDPOINT, headers=_AZURE_HEADERS, json=payload) as response:
            if response.status_code != 200:
                body = await response.aread()
                logger.error(f"❌ Streaming API error {response.status_code}: {body[:200]}")
                return

            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if raw == "[DONE]":
                    break
                try:
                    chunk = json.loads(raw)
                    token = chunk["choices"][0]["delta"].get("content", "")
                    if token:
                        yield token
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue
    
    def _get_fallback_response(self, messages: List[Dict[str, str]]) -> str:
        """Get fallback response when API fails"""
        # Try to extract language from messages
        user_content = messages[-1]["content"].lower() if messages else ""
        
        # Check if Hindi/Hinglish based on content
        if any(word in user_content for word in ["kya", "kaise", "hai", "hain", "aap", "main"]):
            return "Main samjha. Main aapki madad kaise kar sakta hun?"
        else:
            return "I understand. How can I help you?"

# Global instance
byom_voice_service = BYOMVoiceService()

# ==================== HELPER FUNCTIONS ====================

async def generate_business_script_byom(business_info: Dict[str, Any], language: str = "English") -> str:
    """
    Generate business call script using GPT-4o-mini.
    ONE LLM call instead of two (analysis + script merged into single prompt).
    """
    try:
        logger.info(f"🦙 Generating business script (language: {language})")

        biz_name  = business_info.get("name", "Business")
        biz_type  = business_info.get("type", "Business")
        campaign  = business_info.get("campaign", "special offer")
        goal      = business_info.get("goal", "")
        tone      = business_info.get("tone", "Friendly")

        lang_instruction = (
            "Hindi/Hinglish mix (Roman script, conversational)"
            if language.lower() in ["hindi", "hi", "hinglish"]
            else "English"
        )

        # ── Single combined prompt — one round-trip instead of two ──────────────
        combined_prompt = f"""You are a sales call script expert for Indian businesses.

Business: {biz_name} ({biz_type})
Campaign: {campaign}
Goal: {goal}
Language: {lang_instruction}
Tone: {tone}

Write a complete outbound call script. Include:
// [Opening]
Hi {{customer_name}}, this is calling from {biz_name}. How are you today?

// [Introduction & Offer]
<introduce campaign and specific offer with numbers/discounts>

// [Value Proposition]
<key benefit in 1-2 sentences>

// [Objection Handling]
<3 natural responses to common objections>

// [Closing]
<2 ways to close — appointment or WhatsApp follow-up>

// [Fallback]
<polite exit if not interested>

Keep the entire script under 300 words. Output the script ONLY — no preamble."""

        messages = [
            {"role": "system", "content": "You are a concise sales script writer. Output the script only."},
            {"role": "user",   "content": combined_prompt},
        ]

        # 700 tokens ≈ ~500 words — enough for a full script
        script_content = await byom_voice_service.generate_text_response(
            messages, temperature=0.7, max_tokens=700
        )

        if not script_content or "I understand" in script_content or "Main samjha" in script_content:
            logger.warning("⚠️ Got fallback response, using template")
            return create_template_script(business_info, language)

        logger.info("✅ Script generated (single LLM call)")
        return script_content

    except Exception as e:
        logger.error(f"❌ Error generating script: {e}")
        return create_template_script(business_info, language)


async def stream_business_script_byom(business_info: Dict[str, Any], language: str = "English") -> AsyncIterator[str]:
    """
    Stream script tokens for real-time display on the frontend.
    """
    biz_name  = business_info.get("name", "Business")
    biz_type  = business_info.get("type", "Business")
    campaign  = business_info.get("campaign", "special offer")
    goal      = business_info.get("goal", "")
    tone      = business_info.get("tone", "Friendly")

    lang_instruction = (
        "Hindi/Hinglish mix (Roman script, conversational)"
        if language.lower() in ["hindi", "hi", "hinglish"]
        else "English"
    )

    combined_prompt = f"""You are a sales call script expert for Indian businesses.

Business: {biz_name} ({biz_type})
Campaign: {campaign}
Goal: {goal}
Language: {lang_instruction}
Tone: {tone}

Write a complete outbound call script. Include:
// [Opening]
Hi {{customer_name}}, this is calling from {biz_name}. How are you today?

// [Introduction & Offer]
<introduce campaign and specific offer with numbers/discounts>

// [Value Proposition]
<key benefit in 1-2 sentences>

// [Objection Handling]
<3 natural responses to common objections>

// [Closing]
<2 ways to close — appointment or WhatsApp follow-up>

// [Fallback]
<polite exit if not interested>

Keep the entire script under 300 words. Output the script ONLY — no preamble."""

    messages = [
        {"role": "system", "content": "You are a concise sales script writer. Output the script only."},
        {"role": "user",   "content": combined_prompt},
    ]

    async for token in byom_voice_service.stream_text_response(messages, temperature=0.7, max_tokens=700):
        yield token

def create_template_script(business_info: Dict[str, Any], language: str = "English") -> str:
    """Create a proper template script when Llama API fails"""
    business_name = business_info.get('name', 'Business')
    campaign = business_info.get('campaign', 'special offer')
    goal = business_info.get('goal', 'great deal for you')
    
    if language.lower() in ["hindi", "hi", "hinglish"]:
        return f"""Hi {{customer_name}}, this is calling from {business_name}. How are you today?

INTRODUCTION: We have a special offer for you today regarding {campaign}.

VALUE PROPOSITION: {goal}

This is a limited time offer specially designed for valued customers like you.

OBJECTION HANDLING:
- I understand your concern. Would you like to hear more details about this offer?
- This is a special opportunity that won't last long. Can I explain the benefits?
- Many customers have already taken advantage of this offer and are very satisfied.

CLOSING OPTIONS:
- Would you like to proceed with this offer today?
- Shall I send you more details via WhatsApp or email?
- Can I help you get started with this offer right now?

FALLBACK RESPONSES:
- No problem at all. If you change your mind, feel free to contact us anytime.
- Thank you for your time. Have a great day!
- I understand. We'll keep this offer open for you if you'd like to reconsider later."""
    else:
        return f"""Hi {{customer_name}}, this is calling from {business_name}. How are you today?

INTRODUCTION: We have a special offer for you today regarding {campaign}.

VALUE PROPOSITION: {goal}

This is a limited time offer specially designed for valued customers like you.

OBJECTION HANDLING:
- I understand your concern. Would you like to hear more details about this offer?
- This is a special opportunity that won't last long. Can I explain the benefits?
- Many customers have already taken advantage of this offer and are very satisfied.

CLOSING OPTIONS:
- Would you like to proceed with this offer today?
- Shall I send you more details via WhatsApp or email?
- Can I help you get started with this offer right now?

FALLBACK RESPONSES:
- No problem at all. If you change your mind, feel free to contact us anytime.
- Thank you for your time. Have a great day!
- I understand. We'll keep this offer open for you if you'd like to reconsider later."""