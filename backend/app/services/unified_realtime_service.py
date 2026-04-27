"""
Unified GPT Realtime Mini Service
Handles all AI operations using GPT-4 Realtime Mini:
- Text generation and logic
- Speech-to-Text (STT)
- Text-to-Speech (TTS)
- Real-time voice conversations
"""
import asyncio
import json
import websockets
import base64
import logging
import httpx
from typing import Optional, Dict, Any, Callable, List
from app.core.config import settings

logger = logging.getLogger(__name__)

class UnifiedRealtimeService:
    """
    Unified service using GPT-4 Realtime Mini for all AI operations
    """
    
    def __init__(self):
        # Build the complete URLs from separate components
        base_url = settings.AZURE_OPENAI_REALTIME_BASE_URL
        api_version = settings.AZURE_OPENAI_REALTIME_API_VERSION
        deployment = settings.AZURE_OPENAI_REALTIME_DEPLOYMENT
        api_key = settings.AZURE_OPENAI_REALTIME_API_KEY
        
        # WebSocket URL for real-time operations with BYOM support
        self.ws_url = self.build_voice_live_url()
        
        # HTTP URL for text-only operations (use chat completions endpoint)
        # Extract base URL without the realtime path
        if "/openai/realtime" in base_url:
            http_base = base_url.replace("/openai/realtime", "")
        else:
            http_base = base_url
            
        self.http_url = f"{http_base}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
        
        self.api_key = api_key
        self.model = settings.AZURE_OPENAI_REALTIME_MODEL
        self.websocket = None
        
        # Barge-in functionality
        self.openai_ws = None
        self.stream_sid = None
        
        # Usage tracking
        self.current_usage = {
            "input_tokens": 0,
            "output_tokens": 0,
            "input_audio_tokens": 0,
            "output_audio_tokens": 0,
            "total_tokens": 0
        }
    
    def build_voice_live_url(self) -> str:
        """Build the Azure Voice Live WebSocket URL with BYOM profile."""
        base = f"wss://{settings.AZURE_VOICE_LIVE_RESOURCE}.cognitiveservices.azure.com/voice-live/realtime"
        params = (
            f"?api-version=2025-10-01"
            f"&profile={settings.BYOM_MODE}"
            f"&model={settings.BYOM_MODEL_DEPLOYMENT}"
        )
        return base + params
        
    # ==================== TEXT OPERATIONS ====================
    
    async def generate_text(self, messages: List[Dict[str, str]], temperature: float = 0.7, language: str = "English") -> str:
        """
        Generate text response using GPT-4 Realtime Mini WebSocket API
        """
        try:
            logger.info(f"🔥 generate_text called with language: '{language}' (type: {type(language)})")
            logger.info(f"🔥 Messages: {messages}")
            
            # Connect to WebSocket if not connected
            if not self.websocket:
                connected = await self.connect_websocket()
                if not connected:
                    logger.error("🔥 Failed to connect to WebSocket")
                    return self._get_fallback_response(messages, language)
            
            # Configure session for text-only
            await self.configure_text_session(temperature)
            
            # Send conversation items
            for message in messages:
                item_message = {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "message",
                        "role": message["role"],
                        "content": [{"type": "input_text", "text": message["content"]}]
                    }
                }
                await self.websocket.send(json.dumps(item_message))
            
            # Request response
            response_message = {"type": "response.create"}
            await self.websocket.send(json.dumps(response_message))
            
            # Collect text response
            response_text = ""
            
            try:
                async for message in self.websocket:
                    try:
                        data = json.loads(message)
                        event_type = data.get("type")
                        
                        if event_type == "response.text.delta":
                            # Accumulate text response
                            if "delta" in data:
                                response_text += data["delta"]
                        
                        elif event_type == "response.done":
                            # Response completed - capture usage
                            logger.info("🔥 Text response completed via WebSocket")
                            if "response" in data and "usage" in data["response"]:
                                usage = data["response"]["usage"]
                                self._update_usage(usage)
                                logger.info(f"GPT Realtime Mini Usage: {usage}")
                            break
                        
                        elif event_type == "error":
                            logger.error(f"🔥 WebSocket API error: {data}")
                            break
                            
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse WebSocket message: {message}")
                    except Exception as e:
                        logger.error(f"Error processing WebSocket message: {e}")
                        
            except websockets.exceptions.ConnectionClosed:
                logger.info("WebSocket connection closed during text generation")
            except Exception as e:
                logger.error(f"Error in WebSocket response listener: {e}")
            
            # Disconnect after use
            await self.disconnect_websocket()
            
            if response_text.strip():
                logger.info(f"🔥 GPT response received: {response_text[:100]}...")
                return response_text.strip()
            else:
                logger.warning("🔥 No response text received, using fallback")
                return self._get_fallback_response(messages, language)
            
        except Exception as e:
            logger.error(f"🔥 Error in generate_text: {e}")
            # Use language-appropriate fallback
            return self._get_fallback_response(messages, language)
    
    def _get_fallback_response(self, messages: List[Dict[str, str]], language: str) -> str:
        """Get fallback response when API fails"""
        if not messages:
            if language.lower() in ["hindi", "hi", "hinglish"]:
                return "Main samjha. Main aapki madad kaise kar sakta hun?"
            else:
                return "I understand. How can I help you?"
        
        user_message = messages[-1].get("content", "").lower()
        
        # Detect if this is for script generation
        is_script_generation = any(word in user_message for word in ["generate", "script", "business", "call script"])
        
        if is_script_generation:
            # For script generation, return a generic business response
            if language.lower() in ["hindi", "hi", "hinglish"]:
                return "Yeh ek accha business opportunity hai. Customers ko yeh offer pasand aayega."
            else:
                return "This is a great business opportunity. Customers will find this offer appealing."
        
        # Language-specific responses for conversation
        if language.lower() in ["hindi", "hi", "hinglish"]:
            # Hindi responses
            if any(word in user_message for word in ["ok", "okay", "yes", "yeah", "yep", "sure", "haan", "ha", "theek", "accha"]):
                return "Bahut accha! Main aapko is offer ke baare mein aur detail batata hun. Yeh aapke liye special opportunity hai."
            
            elif any(word in user_message for word in ["nahi", "no", "not interested", "busy"]):
                return "Koi baat nahi. Aapka time dene ke liye dhanyawad."
            
            elif any(word in user_message for word in ["kya", "what", "how", "kaise", "kitna"]):
                return "Accha sawal! Yeh offer specially aap jaise customers ke liye hai. Main detail mein explain karta hun."
            
            else:
                return "Main samjha. Yeh offer aapke liye bahut beneficial hai. Kya aap interested hain?"
        else:
            # English responses
            if any(word in user_message for word in ["ok", "okay", "yes", "yeah", "yep", "sure"]):
                return "Great! Let me tell you more about this offer. This is a special opportunity for you."
            
            elif any(word in user_message for word in ["no", "not interested", "busy"]):
                return "No problem. Thank you for your time."
            
            elif any(word in user_message for word in ["what", "how", "tell me"]):
                return "Good question! This offer is specially designed for customers like you. Let me explain in detail."
            
            else:
                return "I understand. This offer could be very beneficial for you. Are you interested?"
    
    async def configure_text_session(self, temperature: float = 0.7):
        """Configure session for text-only operations"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        config = {
            "type": "session.update",
            "session": {
                "modalities": ["text"],  # Text only
                "instructions": "You are a helpful AI assistant. Provide clear and concise responses.",
                "temperature": temperature,
                "max_response_output_tokens": 4096
            }
        }
        
        await self.websocket.send(json.dumps(config))
        logger.info("Text session configured")
    
    async def listen_for_text_responses(self, 
                                      on_text: Optional[Callable[[str], None]] = None,
                                      on_done: Optional[Callable[[], None]] = None):
        """Listen specifically for text responses"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    event_type = data.get("type")
                    
                    if event_type == "response.text.delta":
                        # Text response chunk
                        if on_text and "delta" in data:
                            on_text(data["delta"])
                    
                    elif event_type == "response.done":
                        # Response completed - capture usage
                        logger.info("Text response completed")
                        if "response" in data and "usage" in data["response"]:
                            usage = data["response"]["usage"]
                            self._update_usage(usage)
                            logger.info(f"GPT Realtime Mini Usage: {usage}")
                        if on_done:
                            on_done()
                        break
                    
                    elif event_type == "error":
                        # Error occurred
                        logger.error(f"Text API error: {data}")
                        break
                        
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse text message: {message}")
                except Exception as e:
                    logger.error(f"Error processing text message: {e}")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("Text WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error in text response listener: {e}")
    
    def _update_usage(self, usage_data: Dict[str, Any]):
        """Update usage tracking with new data"""
        try:
            if "input_tokens" in usage_data:
                self.current_usage["input_tokens"] += usage_data["input_tokens"]
            if "output_tokens" in usage_data:
                self.current_usage["output_tokens"] += usage_data["output_tokens"]
            if "input_audio_tokens" in usage_data:
                self.current_usage["input_audio_tokens"] += usage_data["input_audio_tokens"]
            if "output_audio_tokens" in usage_data:
                self.current_usage["output_audio_tokens"] += usage_data["output_audio_tokens"]
            if "total_tokens" in usage_data:
                self.current_usage["total_tokens"] += usage_data["total_tokens"]
            
            logger.info(f"Updated usage: {self.current_usage}")
        except Exception as e:
            logger.error(f"Error updating usage: {e}")
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics"""
        return self.current_usage.copy()
    
    def reset_usage_stats(self):
        """Reset usage statistics"""
        self.current_usage = {
            "input_tokens": 0,
            "output_tokens": 0,
            "input_audio_tokens": 0,
            "output_audio_tokens": 0,
            "total_tokens": 0
        }
        logger.info("Usage statistics reset")
    
    def print_usage_summary(self):
        """Print usage summary after call completion"""
        usage = self.current_usage
        print("=" * 50)
        print("GPT REALTIME MINI USAGE SUMMARY")
        print("=" * 50)
        print(f"Input Tokens: {usage['input_tokens']}")
        print(f"Output Tokens: {usage['output_tokens']}")
        print(f"Input Audio Tokens: {usage['input_audio_tokens']}")
        print(f"Output Audio Tokens: {usage['output_audio_tokens']}")
        print(f"Total Tokens: {usage['total_tokens']}")
        print("=" * 50)
    
    async def analyze_business(self, business_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze business information and generate insights
        """
        messages = [
            {
                "role": "system",
                "content": """You are a business analysis expert. Analyze the given business information and provide structured insights in JSON format.

Return a JSON object with these fields:
- business_type: Type of business
- target_audience: Target customers
- key_value_proposition: Main benefit/offer
- pain_points: List of customer problems this solves
- call_to_action: What action customer should take
- tone_recommendation: Recommended tone for communication"""
            },
            {
                "role": "user",
                "content": f"Analyze this business: {json.dumps(business_info)}"
            }
        ]
        
        response = await self.generate_text(messages, temperature=0.6, language="English")  # Use minimum temperature
        
        try:
            # Try to parse as JSON
            return json.loads(response)
        except json.JSONDecodeError:
            # If not valid JSON, return structured response
            return {
                "business_type": "General Business",
                "target_audience": "General Customers",
                "key_value_proposition": response[:200],
                "pain_points": ["Customer needs solutions"],
                "call_to_action": "Contact us for more information",
                "tone_recommendation": "Professional and friendly"
            }
    
    async def generate_call_script(self, business_analysis: Dict[str, Any], language: str = "English") -> Dict[str, Any]:
        """
        Generate call script based on business analysis
        """
        # Fix language mapping to handle frontend values properly
        logger.info(f"🔥 generate_call_script received language: '{language}' (type: {type(language)})")
        
        if language.lower() in ["hindi", "hi", "hinglish"]:
            lang_instruction = "Hindi/Hinglish mix"
            is_english = False
        else:  # English, english, or any other value
            lang_instruction = "English"
            is_english = True
        
        logger.info(f"🔥 Language mapping: '{language}' -> '{lang_instruction}' (is_english: {is_english})")
        
        messages = [
            {
                "role": "system",
                "content": f"""You are a call script expert. Generate a structured call script in {lang_instruction} based on the business analysis.

Return a JSON object with these fields:
- opening_line: First thing to say when call is answered
- introduction: Introduce the business and purpose
- value_proposition: Present the main offer/benefit
- objection_handling: List of responses to common objections
- closing_lines: List of different ways to close the call
- fallback_responses: List of what to say if customer is not interested

Keep responses natural and conversational for phone calls."""
            },
            {
                "role": "user",
                "content": f"Generate call script for: {json.dumps(business_analysis)}"
            }
        ]
        
        response = await self.generate_text(messages, temperature=0.7, language=language)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Language-appropriate fallback structured response
            if is_english:
                return {
                    "opening_line": "Hello! This is calling from [Business Name].",
                    "introduction": "We have a special offer for you today.",
                    "value_proposition": response[:300] if response else "This is a great opportunity for you.",
                    "objection_handling": ["I understand your concern.", "Can I tell you a bit more about this?"],
                    "closing_lines": ["Are you interested?", "Shall I send you more details?"],
                    "fallback_responses": ["No problem, have a great day!", "Thank you for your time!"]
                }
            else:
                return {
                    "opening_line": "Namaste! Main [Business Name] se bol raha hun.",
                    "introduction": "Hum aapke liye ek special offer lekar aaye hain.",
                    "value_proposition": response[:300] if response else "Yeh aapke liye bahut beneficial hoga.",
                    "objection_handling": ["Main samajh sakta hun aapki concern.", "Kya main aapko thoda aur detail mein bata sakta hun?"],
                    "closing_lines": ["Kya aap interested hain?", "Shall I send you more details?"],
                    "fallback_responses": ["No problem, have a great day!", "Dhanyawad, aapka din shubh ho!"]
                }
    
    # ==================== VOICE OPERATIONS ====================
    
    async def connect_websocket(self):
        """Establish WebSocket connection for real-time operations"""
        try:
            logger.info(f"Connecting to: {self.ws_url[:50]}...")
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "OpenAI-Beta": "realtime=v1"
            }
            
            self.websocket = await websockets.connect(
                self.ws_url,
                extra_headers=headers,
                ping_interval=20,
                ping_timeout=10
            )
            
            # Also set openai_ws for barge-in functionality
            self.openai_ws = self.websocket
            
            logger.info("Connected to GPT Realtime Mini WebSocket")
            return True
            
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def disconnect_websocket(self):
        """Close WebSocket connection"""
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
        
        if self.openai_ws and self.openai_ws != self.websocket:
            await self.openai_ws.close()
        
        self.openai_ws = None
        self.stream_sid = None
        logger.info("Disconnected from GPT Realtime Mini WebSocket")
    
    async def configure_voice_session(self, agent_script: str, language: str = "hi"):
        """Configure voice conversation session"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        lang_instruction = "Hindi/Hinglish mix" if language == "hi" else "English"
        
        config = {
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "instructions": f"""You are a helpful AI agent for business calls.

Your script: {agent_script}

Guidelines:
- Speak in {lang_instruction}
- Be conversational and natural
- Follow the script but adapt based on customer responses
- Keep responses concise for phone calls (max 2-3 sentences)
- Be polite and professional
- If customer shows interest, try to get their details
- If not interested, politely end the call""",
                "voice": "alloy",
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm16",
                "input_audio_transcription": {
                    "model": "whisper-1"
                },
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 200
                },
                "temperature": 0.8,
                "max_response_output_tokens": 4096
            }
        }
        
        await self.websocket.send(json.dumps(config))
        logger.info("Voice session configured")
    
    async def send_audio(self, audio_data: bytes):
        """Send audio data for STT processing"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        
        message = {
            "type": "input_audio_buffer.append",
            "audio": audio_base64
        }
        
        await self.websocket.send(json.dumps(message))
    
    async def commit_audio(self):
        """Commit audio buffer and trigger response"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        message = {"type": "input_audio_buffer.commit"}
        await self.websocket.send(json.dumps(message))
    
    async def send_text_to_voice(self, text: str):
        """Send text and get voice response"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        message = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": text}]
            }
        }
        
        await self.websocket.send(json.dumps(message))
        
        # Trigger response
        response_message = {"type": "response.create"}
        await self.websocket.send(json.dumps(response_message))
    
    async def listen_for_voice_responses(self, 
                                       on_audio: Optional[Callable[[bytes], None]] = None,
                                       on_text: Optional[Callable[[str], None]] = None,
                                       on_transcript: Optional[Callable[[str], None]] = None):
        """Listen for voice responses (TTS output and STT transcripts)"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    event_type = data.get("type")
                    
                    if event_type == "response.audio.delta":
                        # TTS audio output
                        if on_audio and "delta" in data:
                            audio_data = base64.b64decode(data["delta"])
                            on_audio(audio_data)
                    
                    elif event_type == "response.text.delta":
                        # Text response
                        if on_text and "delta" in data:
                            on_text(data["delta"])
                    
                    elif event_type == "conversation.item.input_audio_transcription.completed":
                        # STT transcript
                        if on_transcript and "transcript" in data:
                            on_transcript(data["transcript"])
                    
                    elif event_type == "response.done":
                        # Response completed - capture usage
                        logger.info("Voice response completed")
                        if "response" in data and "usage" in data["response"]:
                            usage = data["response"]["usage"]
                            self._update_usage(usage)
                            logger.info(f"GPT Realtime Mini Voice Usage: {usage}")
                    
                    elif event_type == "error":
                        logger.error(f"Voice API error: {data}")
                    
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse voice message: {message}")
                except Exception as e:
                    logger.error(f"Error processing voice message: {e}")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("Voice WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error in voice response listener: {e}")
    
    # ==================== BARGE-IN FUNCTIONALITY ====================
    
    async def handle_openai_event(self, event: dict, twilio_ws):
        """Handle OpenAI WebSocket events with barge-in support"""
        event_type = event.get("type")
        
        # ── Barge-in: user started speaking while agent was talking ──
        if event_type == "input_audio_buffer.speech_started":
            logger.info("🛑 Barge-in detected — user interrupted agent")
            
            # 1. Tell OpenAI to cancel the current response
            await self.openai_ws.send(json.dumps({"type": "response.cancel"}))
            
            # 2. Clear the audio buffer so stale agent audio doesn't play
            await self.openai_ws.send(json.dumps({"type": "input_audio_buffer.clear"}))
            
            # 3. Tell Twilio to stop playing (send clear mark)
            if twilio_ws and self.stream_sid:
                await twilio_ws.send(json.dumps({
                    "event": "clear",
                    "streamSid": self.stream_sid
                }))
            
            logger.info("✅ Barge-in handled — now listening to user")
        
        # ── Agent audio chunk to send to Twilio ──
        elif event_type == "response.audio.delta":
            audio_chunk = event.get("delta", "")
            if audio_chunk and twilio_ws and self.stream_sid:
                await twilio_ws.send(json.dumps({
                    "event": "media",
                    "streamSid": self.stream_sid,
                    "media": {
                        "payload": audio_chunk  # already base64 mulaw 8kHz from OpenAI
                    }
                }))
        
        # ── Response done ──
        elif event_type == "response.audio.done":
            logger.info("Agent finished speaking")
        
        # ── Handle other events ──
        elif event_type == "response.text.delta":
            # Text response chunk
            if "delta" in event:
                logger.debug(f"Agent text: {event['delta']}")
        
        elif event_type == "conversation.item.input_audio_transcription.completed":
            # User speech transcript
            if "transcript" in event:
                logger.info(f"User said: {event['transcript']}")
        
        elif event_type == "response.done":
            # Response completed - capture usage
            logger.info("OpenAI response completed")
            if "response" in event and "usage" in event["response"]:
                usage = event["response"]["usage"]
                self._update_usage(usage)
                logger.info(f"GPT Realtime Mini Usage: {usage}")
        
        elif event_type == "error":
            logger.error(f"OpenAI API error: {event}")
    
    async def handle_twilio_message(self, message: str):
        """Handle Twilio WebSocket messages with audio forwarding"""
        try:
            data = json.loads(message)
            event = data.get("event")
            
            if event == "start":
                self.stream_sid = data["start"]["streamSid"]
                logger.info(f"Stream started: {self.stream_sid}")
            
            elif event == "media":
                # Forward caller's audio to OpenAI
                audio_payload = data["media"]["payload"]  # base64 mulaw
                if self.openai_ws:
                    await self.openai_ws.send(json.dumps({
                        "type": "input_audio_buffer.append",
                        "audio": audio_payload
                    }))
            
            elif event == "stop":
                logger.info("Twilio stream stopped")
                await self.cleanup()
                
        except json.JSONDecodeError:
            logger.error(f"Failed to parse Twilio message: {message}")
        except Exception as e:
            logger.error(f"Error handling Twilio message: {e}")
    
    async def setup_barge_in_session(self, agent_script: str, language: str = "hi"):
        """Setup a barge-in enabled session with OpenAI"""
        if not self.openai_ws:
            # Connect to OpenAI WebSocket
            self.openai_ws = await self.connect_websocket()
            if not self.openai_ws:
                raise Exception("Failed to connect to OpenAI WebSocket")
        
        # Configure session for barge-in
        lang_instruction = "Hindi/Hinglish mix" if language == "hi" else "English"
        
        config = {
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "instructions": f"""You are a helpful AI agent for business calls.

Your script: {agent_script}

Guidelines:
- Speak in {lang_instruction}
- Be conversational and natural
- Follow the script but adapt based on customer responses
- Keep responses concise for phone calls (max 2-3 sentences)
- Be polite and professional
- If customer shows interest, try to get their details
- If not interested, politely end the call
- Handle interruptions gracefully""",
                "voice": "alloy",
                "input_audio_format": "g711_ulaw",  # Twilio format
                "output_audio_format": "g711_ulaw", # Twilio format
                "input_audio_transcription": {
                    "model": "whisper-1"
                },
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.5,
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 500  # Allow for barge-in
                },
                "temperature": 0.8,
                "max_response_output_tokens": 4096
            }
        }
        
        await self.openai_ws.send(json.dumps(config))
        logger.info("Barge-in session configured")
    
    async def cleanup(self):
        """Cleanup WebSocket connections"""
        if self.openai_ws:
            await self.openai_ws.close()
            self.openai_ws = None
        
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
        
        self.stream_sid = None
        logger.info("Barge-in session cleaned up")
    
    # ==================== CONVENIENCE METHODS ====================
    
    async def create_voice_conversation(self, agent_script: str, language: str = "hi"):
        """Create a complete voice conversation session"""
        if await self.connect_websocket():
            await self.configure_voice_session(agent_script, language)
            return True
        return False
    
    async def create_barge_in_conversation(self, agent_script: str, language: str = "hi"):
        """Create a barge-in enabled voice conversation session"""
        if await self.connect_websocket():
            await self.setup_barge_in_session(agent_script, language)
            return True
        return False
    
    async def text_to_speech(self, text: str, language: str = "hi") -> bytes:
        """Convert text to speech using the voice session"""
        # This would require a separate WebSocket session for TTS only
        # For now, we'll use the voice conversation method
        if not self.websocket:
            if not await self.connect_websocket():
                raise Exception("Failed to connect for TTS")
        
        # Configure for TTS only
        await self.configure_voice_session("Convert this text to speech", language)
        
        # Send text and collect audio
        audio_chunks = []
        
        def collect_audio(audio_data: bytes):
            audio_chunks.append(audio_data)
        
        # Start listening
        listen_task = asyncio.create_task(
            self.listen_for_voice_responses(on_audio=collect_audio)
        )
        
        # Send text
        await self.send_text_to_voice(text)
        
        # Wait a bit for response
        await asyncio.sleep(2)
        
        # Cancel listening
        listen_task.cancel()
        
        # Combine audio chunks
        if audio_chunks:
            return b''.join(audio_chunks)
        else:
            raise Exception("No audio generated")

# Global instance
unified_service = UnifiedRealtimeService()

# ==================== HELPER FUNCTIONS ====================

async def generate_business_script(business_info: Dict[str, Any], language: str = "English") -> str:
    """Generate complete business call script"""
    try:
        logger.info(f"🔥 GENERATE_BUSINESS_SCRIPT DEBUG:")
        logger.info(f"   Language parameter: '{language}' (type: {type(language)})")
        logger.info(f"   Business info: {business_info}")
        
        # Create language-specific system prompt
        if language.lower() in ["hindi", "hi", "hinglish"]:
            system_prompt = """You are a business analysis expert. Analyze the given business information and provide structured insights in JSON format.

Return a JSON object with these fields in Hindi/Hinglish:
- business_type: Type of business
- target_audience: Target customers  
- key_value_proposition: Main benefit/offer
- pain_points: List of customer problems this solves
- call_to_action: What action customer should take
- tone_recommendation: Recommended tone for communication

IMPORTANT: Respond in Hindi/Hinglish mix as appropriate for Indian business context. Use Devanagari script for Hindi words."""
        else:
            system_prompt = """You are a business analysis expert. Analyze the given business information and provide structured insights in JSON format.

Return a JSON object with these fields in English:
- business_type: Type of business
- target_audience: Target customers
- key_value_proposition: Main benefit/offer
- pain_points: List of customer problems this solves
- call_to_action: What action customer should take
- tone_recommendation: Recommended tone for communication

IMPORTANT: Respond ONLY in English. Do not use any Hindi, Hinglish, or non-English words. Use clear, professional English throughout."""
        
        # Analyze business with language-specific prompt
        analysis_messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Analyze this business: {json.dumps(business_info)}"}
        ]
        
        analysis_response = await unified_service.generate_text(analysis_messages, temperature=0.6, language=language)
        logger.info(f"🔥 Business analysis response: {analysis_response[:200]}...")
        
        try:
            analysis = json.loads(analysis_response)
        except json.JSONDecodeError:
            # Create fallback analysis
            analysis = {
                "business_type": business_info.get("type", "General Business"),
                "target_audience": "General Customers",
                "key_value_proposition": analysis_response[:200] if analysis_response else "Great opportunity",
                "pain_points": ["Customer needs solutions"],
                "call_to_action": "Contact us for more information",
                "tone_recommendation": "Professional and friendly"
            }
        
        logger.info(f"🔥 Business analysis completed: {analysis}")
        
        # Generate script with language-specific prompt
        if language.lower() in ["hindi", "hi", "hinglish"]:
            script_system_prompt = f"""You are a call script expert. Generate a structured call script in Hindi/Hinglish based on the business analysis.

Return a JSON object with these fields in Hindi/Hinglish:
- opening_line: First thing to say when call is answered (in Hindi/Hinglish)
- introduction: Introduce the business and purpose (in Hindi/Hinglish)
- value_proposition: Present the main offer/benefit (in Hindi/Hinglish)
- objection_handling: List of responses to common objections (in Hindi/Hinglish)
- closing_lines: List of different ways to close the call (in Hindi/Hinglish)
- fallback_responses: List of what to say if customer is not interested (in Hindi/Hinglish)

IMPORTANT: Use Hindi/Hinglish mix with Devanagari script. Keep responses natural and conversational for phone calls."""
        else:
            script_system_prompt = f"""You are a call script expert. Generate a structured call script in English based on the business analysis.

Return a JSON object with these fields in English:
- opening_line: First thing to say when call is answered (in English)
- introduction: Introduce the business and purpose (in English)
- value_proposition: Present the main offer/benefit (in English)
- objection_handling: List of responses to common objections (in English)
- closing_lines: List of different ways to close the call (in English)
- fallback_responses: List of what to say if customer is not interested (in English)

IMPORTANT: Use ONLY English language. Do not use any Hindi, Hinglish, Devanagari script, or non-English words. Keep responses natural and conversational for phone calls in clear English."""
        
        script_messages = [
            {"role": "system", "content": script_system_prompt},
            {"role": "user", "content": f"Generate call script for: {json.dumps(analysis)}"}
        ]
        
        logger.info(f"🔥 Calling generate_text for script with language: '{language}'")
        script_response = await unified_service.generate_text(script_messages, temperature=0.7, language=language)
        logger.info(f"🔥 Script response: {script_response[:200]}...")
        
        try:
            script_data = json.loads(script_response)
        except json.JSONDecodeError:
            # Create language-appropriate fallback
            if language.lower() in ["hindi", "hi", "hinglish"]:
                script_data = {
                    "opening_line": f"Namaste! Main {business_info.get('name', 'Business')} se bol raha hun.",
                    "introduction": "Hum aapke liye ek special offer lekar aaye hain.",
                    "value_proposition": script_response[:300] if script_response else "Yeh aapke liye bahut beneficial hoga.",
                    "objection_handling": ["Main samajh sakta hun aapki concern.", "Kya main aapko thoda aur detail mein bata sakta hun?"],
                    "closing_lines": ["Kya aap interested hain?", "Shall I send you more details?"],
                    "fallback_responses": ["No problem, have a great day!", "Dhanyawad, aapka din shubh ho!"]
                }
            else:
                script_data = {
                    "opening_line": f"Hello! This is calling from {business_info.get('name', 'Business')}.",
                    "introduction": "We have a special offer for you today.",
                    "value_proposition": script_response[:300] if script_response else "This is a great opportunity for you.",
                    "objection_handling": ["I understand your concern.", "Can I tell you a bit more about this?"],
                    "closing_lines": ["Are you interested?", "Shall I send you more details?"],
                    "fallback_responses": ["No problem, have a great day!", "Thank you for your time!"]
                }
        
        # Format as readable script
        script = f"""
OPENING: {script_data.get('opening_line', 'Hello!')}

INTRODUCTION: {script_data.get('introduction', 'We have a special offer for you.')}

VALUE PROPOSITION: {script_data.get('value_proposition', 'This will benefit you greatly.')}

OBJECTION HANDLING:
{chr(10).join(f"- {obj}" for obj in script_data.get('objection_handling', ['I understand your concern.']))}

CLOSING OPTIONS:
{chr(10).join(f"- {close}" for close in script_data.get('closing_lines', ['Are you interested?']))}

FALLBACK RESPONSES:
{chr(10).join(f"- {fallback}" for fallback in script_data.get('fallback_responses', ['Thank you for your time.']))}
        """.strip()
        
        logger.info(f"🔥 Final formatted script preview: {script[:200]}...")
        return script
        
    except Exception as e:
        logger.error(f"Error generating business script: {e}")
        
        # Language-appropriate fallback script
        if language.lower() in ["hindi", "hi", "hinglish"]:
            return f"""
OPENING: Namaste! Main {business_info.get('name', 'Business')} se bol raha hun.

INTRODUCTION: Hum aapke liye ek special offer lekar aaye hain.

VALUE PROPOSITION: Yeh aapke liye bahut beneficial hoga.

OBJECTION HANDLING:
- Main samajh sakta hun aapki concern.
- Kya main aapko thoda aur detail mein bata sakta hun?

CLOSING OPTIONS:
- Kya aap interested hain?
- Shall I send you more details?

FALLBACK RESPONSES:
- No problem, have a great day!
- Dhanyawad, aapka din shubh ho!
            """.strip()
        else:
            return f"""
OPENING: Hello! This is calling from {business_info.get('name', 'Business')}.

INTRODUCTION: We have a special offer for you today.

VALUE PROPOSITION: This is a great opportunity that could benefit you.

OBJECTION HANDLING:
- I understand your concern.
- Can I tell you a bit more about this?

CLOSING OPTIONS:
- Are you interested?
- Shall I send you more details?

FALLBACK RESPONSES:
- No problem, have a great day!
- Thank you for your time!
            """.strip()

async def test_unified_service():
    """Test all unified service capabilities"""
    try:
        logger.info("🧪 Testing Unified GPT Realtime Mini Service")
        
        # Test 1: Text generation
        logger.info("1️⃣ Testing text generation...")
        messages = [{"role": "user", "content": "Say hello in Hindi"}]
        text_response = await unified_service.generate_text(messages, language="Hindi")
        logger.info(f"✅ Text response: {text_response[:100]}...")
        
        # Test 2: Business analysis
        logger.info("2️⃣ Testing business analysis...")
        business_info = {"name": "Test Restaurant", "type": "Food", "location": "Mumbai"}
        analysis = await unified_service.analyze_business(business_info)
        logger.info(f"✅ Business analysis: {analysis.get('business_type', 'Unknown')}")
        
        # Test 3: Script generation
        logger.info("3️⃣ Testing script generation...")
        script = await generate_business_script(business_info)
        logger.info(f"✅ Script generated: {len(script)} characters")
        
        # Test 4: WebSocket connection
        logger.info("4️⃣ Testing WebSocket connection...")
        connected = await unified_service.connect_websocket()
        if connected:
            logger.info("✅ WebSocket connected successfully")
            await unified_service.disconnect_websocket()
        else:
            logger.error("❌ WebSocket connection failed")
        
        logger.info("🎉 All tests completed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Unified service test failed: {e}")
        return False