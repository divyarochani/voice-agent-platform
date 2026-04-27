import asyncio
import json
import logging
from typing import Dict, Optional, Callable
from fastapi import WebSocket
import azure.cognitiveservices.speech as speechsdk
from app.core.config import settings
from app.services.azure_speech_service import azure_speech_service

logger = logging.getLogger(__name__)

class LiveSpeechSession:
    def __init__(self, websocket: WebSocket, session_id: str):
        self.websocket = websocket
        self.session_id = session_id
        self.speech_recognizer: Optional[speechsdk.SpeechRecognizer] = None
        self.audio_stream: Optional[speechsdk.audio.PushAudioInputStream] = None
        self.is_active = False
        self.language = "en-US"
        
    async def start_recognition(self, language: str = "en-US"):
        """Start live speech recognition."""
        try:
            self.language = language
            
            # Callback for recognized speech
            def on_speech_recognized(text: str):
                if self.is_active:
                    asyncio.create_task(self._send_transcript(text))
            
            # Start stream recognition
            self.speech_recognizer, self.audio_stream = await azure_speech_service.start_stream_recognition(
                on_speech_recognized,
                language
            )
            
            if self.speech_recognizer and self.audio_stream:
                self.is_active = True
                await self._send_message({
                    "type": "recognition_started",
                    "session_id": self.session_id,
                    "language": language
                })
                logger.info(f"Started live speech recognition for session {self.session_id}")
            else:
                await self._send_error("Failed to start speech recognition")
                
        except Exception as e:
            logger.error(f"Error starting recognition: {e}")
            await self._send_error(f"Recognition error: {str(e)}")
    
    async def process_audio_chunk(self, audio_data: bytes):
        """Process incoming audio chunk."""
        try:
            if self.audio_stream and self.is_active:
                self.audio_stream.write(audio_data)
        except Exception as e:
            logger.error(f"Error processing audio chunk: {e}")
            await self._send_error(f"Audio processing error: {str(e)}")
    
    async def stop_recognition(self):
        """Stop live speech recognition."""
        try:
            self.is_active = False
            
            if self.speech_recognizer:
                self.speech_recognizer.stop_continuous_recognition()
                self.speech_recognizer = None
            
            if self.audio_stream:
                self.audio_stream.close()
                self.audio_stream = None
            
            await self._send_message({
                "type": "recognition_stopped",
                "session_id": self.session_id
            })
            logger.info(f"Stopped live speech recognition for session {self.session_id}")
            
        except Exception as e:
            logger.error(f"Error stopping recognition: {e}")
    
    async def synthesize_speech(self, text: str, voice_name: str = "en-US-AriaNeural"):
        """Synthesize speech and send audio data."""
        try:
            audio_data = await azure_speech_service.text_to_speech(text, voice_name)
            
            if audio_data:
                await self._send_message({
                    "type": "speech_synthesis",
                    "session_id": self.session_id,
                    "audio_data": audio_data.hex(),  # Send as hex string
                    "text": text
                })
            else:
                await self._send_error("Speech synthesis failed")
                
        except Exception as e:
            logger.error(f"Error synthesizing speech: {e}")
            await self._send_error(f"Synthesis error: {str(e)}")
    
    async def _send_transcript(self, text: str):
        """Send transcript to client."""
        await self._send_message({
            "type": "transcript",
            "session_id": self.session_id,
            "text": text,
            "language": self.language
        })
    
    async def _send_message(self, message: dict):
        """Send message to WebSocket client."""
        try:
            await self.websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending WebSocket message: {e}")
    
    async def _send_error(self, error_message: str):
        """Send error message to client."""
        await self._send_message({
            "type": "error",
            "session_id": self.session_id,
            "message": error_message
        })

class LiveSpeechManager:
    def __init__(self):
        self.sessions: Dict[str, LiveSpeechSession] = {}
    
    async def create_session(self, websocket: WebSocket, session_id: str) -> LiveSpeechSession:
        """Create a new live speech session."""
        session = LiveSpeechSession(websocket, session_id)
        self.sessions[session_id] = session
        logger.info(f"Created live speech session: {session_id}")
        return session
    
    async def remove_session(self, session_id: str):
        """Remove a live speech session."""
        if session_id in self.sessions:
            session = self.sessions[session_id]
            await session.stop_recognition()
            del self.sessions[session_id]
            logger.info(f"Removed live speech session: {session_id}")
    
    def get_session(self, session_id: str) -> Optional[LiveSpeechSession]:
        """Get a live speech session."""
        return self.sessions.get(session_id)

# Global manager instance
live_speech_manager = LiveSpeechManager()