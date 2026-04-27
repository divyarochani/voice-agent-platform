"""
Azure OpenAI Realtime API Service
Handles real-time voice conversations with built-in STT/TTS
"""
import asyncio
import json
import websockets
import base64
import logging
from typing import Optional, Dict, Any, Callable
from app.core.config import settings

logger = logging.getLogger(__name__)

class RealtimeVoiceService:
    """
    Service for handling real-time voice conversations using Azure OpenAI Realtime API
    """
    
    def __init__(self):
        # Build the complete WebSocket URL from separate components
        base_url = settings.AZURE_OPENAI_REALTIME_BASE_URL
        api_version = settings.AZURE_OPENAI_REALTIME_API_VERSION
        deployment = settings.AZURE_OPENAI_REALTIME_DEPLOYMENT
        
        # Convert HTTPS to WSS for WebSocket
        if base_url.startswith("https://"):
            ws_base = base_url.replace("https://", "wss://")
        else:
            ws_base = base_url
            
        # Build complete WebSocket URL
        self.ws_url = f"{ws_base}/openai/realtime?api-version={api_version}&deployment={deployment}"
        
        # Add API key as query parameter for Azure OpenAI
        self.ws_url += f"&api-key={settings.AZURE_OPENAI_REALTIME_API_KEY}"
            
        self.api_key = settings.AZURE_OPENAI_REALTIME_API_KEY
        self.model = settings.AZURE_OPENAI_REALTIME_MODEL
        self.websocket = None
        
    async def connect(self):
        """Establish WebSocket connection to Azure OpenAI Realtime API"""
        try:
            print(f"DEBUG - Connecting to: {self.ws_url}")
            
            # Use both Authorization header and OpenAI-Beta header for Azure OpenAI
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "OpenAI-Beta": "realtime=v1"
            }
            
            print(f"DEBUG - Headers: {headers}")
            
            self.websocket = await websockets.connect(
                self.ws_url,
                extra_headers=headers,
                ping_interval=20,
                ping_timeout=10
            )
            
            logger.info("Connected to Azure OpenAI Realtime API")
            print("✅ Connected successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Realtime API: {e}")
            print(f"❌ Connection error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def disconnect(self):
        """Close WebSocket connection"""
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
            logger.info("Disconnected from Azure OpenAI Realtime API")
    
    async def configure_session(self, agent_script: str, language: str = "hi"):
        """Configure the conversation session with agent script and settings"""
        config = {
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "instructions": f"""You are a helpful AI Kainskep agent for a business. 
                
Your script: {agent_script}

Guidelines:
- Speak in {language} (Hindi/Hinglish mix is preferred)
- Be conversational and natural
- Follow the script but adapt based on customer responses
- Keep responses concise for phone calls (max 2-3 sentences)
- Be polite and professional
- If customer shows interest, try to get their details or schedule a callback
- If not interested, politely end the call""",
                "voice": "alloy",  # You can change this to other voices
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
                "tools": [],
                "tool_choice": "none",
                "temperature": 0.8,
                "max_response_output_tokens": 4096
            }
        }
        
        await self.websocket.send(json.dumps(config))
        logger.info("Session configured with agent script")
    
    async def send_audio(self, audio_data: bytes):
        """Send audio data to the API"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        # Convert audio to base64
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        
        message = {
            "type": "input_audio_buffer.append",
            "audio": audio_base64
        }
        
        await self.websocket.send(json.dumps(message))
    
    async def commit_audio(self):
        """Commit the audio buffer and trigger response generation"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        message = {"type": "input_audio_buffer.commit"}
        await self.websocket.send(json.dumps(message))
    
    async def send_text(self, text: str):
        """Send text message to the API"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        message = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": text
                    }
                ]
            }
        }
        
        await self.websocket.send(json.dumps(message))
        
        # Trigger response
        response_message = {"type": "response.create"}
        await self.websocket.send(json.dumps(response_message))
    
    async def listen_for_responses(self, 
                                 on_audio: Optional[Callable[[bytes], None]] = None,
                                 on_text: Optional[Callable[[str], None]] = None,
                                 on_transcript: Optional[Callable[[str], None]] = None):
        """Listen for responses from the API"""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    event_type = data.get("type")
                    
                    # Handle different event types
                    if event_type == "response.audio.delta":
                        # Audio response chunk
                        if on_audio and "delta" in data:
                            audio_data = base64.b64decode(data["delta"])
                            on_audio(audio_data)
                    
                    elif event_type == "response.text.delta":
                        # Text response chunk
                        if on_text and "delta" in data:
                            on_text(data["delta"])
                    
                    elif event_type == "conversation.item.input_audio_transcription.completed":
                        # User speech transcription
                        if on_transcript and "transcript" in data:
                            on_transcript(data["transcript"])
                    
                    elif event_type == "response.done":
                        # Response completed
                        logger.info("Response completed")
                    
                    elif event_type == "error":
                        # Error occurred
                        logger.error(f"Realtime API error: {data}")
                    
                    else:
                        # Log other events for debugging
                        logger.debug(f"Received event: {event_type}")
                        
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse message: {message}")
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error in listen_for_responses: {e}")

# Global instance
realtime_service = RealtimeVoiceService()

async def create_voice_conversation(agent_script: str, language: str = "hi"):
    """
    Create a new voice conversation session
    Returns the service instance for handling the conversation
    """
    service = RealtimeVoiceService()
    
    if await service.connect():
        await service.configure_session(agent_script, language)
        return service
    else:
        raise Exception("Failed to connect to Realtime API")

async def test_realtime_connection():
    """Test the Realtime API connection"""
    try:
        service = RealtimeVoiceService()
        connected = await service.connect()
        
        if connected:
            logger.info("✅ Realtime API connection successful")
            await service.disconnect()
            return True
        else:
            logger.error("❌ Realtime API connection failed")
            return False
            
    except Exception as e:
        logger.error(f"❌ Realtime API test failed: {e}")
        return False