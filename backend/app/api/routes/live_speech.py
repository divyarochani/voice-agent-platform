import json
import uuid
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import Response
from app.services.live_speech_service import live_speech_manager
from app.services.azure_speech_service import azure_speech_service

logger = logging.getLogger(__name__)
router = APIRouter()

@router.websocket("/ws/live-speech")
async def live_speech_websocket(websocket: WebSocket):
    """WebSocket endpoint for live speech recognition and synthesis."""
    await websocket.accept()
    session_id = str(uuid.uuid4())
    session = None
    
    try:
        # Create session
        session = await live_speech_manager.create_session(websocket, session_id)
        
        # Send initial connection message
        await websocket.send_text(json.dumps({
            "type": "connected",
            "session_id": session_id,
            "message": "Live speech session connected"
        }))
        
        # Handle incoming messages
        while True:
            try:
                # Receive message
                data = await websocket.receive()
                
                if "text" in data:
                    # Handle text messages (commands)
                    message = json.loads(data["text"])
                    await handle_text_message(session, message)
                
                elif "bytes" in data:
                    # Handle binary data (audio)
                    await session.process_audio_chunk(data["bytes"])
                    
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for session {session_id}")
                break
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON format"
                }))
            except Exception as e:
                logger.error(f"Error in WebSocket loop: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"Server error: {str(e)}"
                }))
                
    except Exception as e:
        logger.error(f"WebSocket connection error: {e}")
    finally:
        # Cleanup
        if session:
            await live_speech_manager.remove_session(session_id)

async def handle_text_message(session, message: dict):
    """Handle text-based WebSocket messages."""
    message_type = message.get("type")
    
    if message_type == "start_recognition":
        language = message.get("language", "en-US")
        await session.start_recognition(language)
    
    elif message_type == "stop_recognition":
        await session.stop_recognition()
    
    elif message_type == "synthesize_speech":
        text = message.get("text", "")
        voice_name = message.get("voice_name", "en-US-AriaNeural")
        if text:
            await session.synthesize_speech(text, voice_name)
    
    elif message_type == "change_language":
        language = message.get("language", "en-US")
        # Restart recognition with new language
        await session.stop_recognition()
        await session.start_recognition(language)
    
    else:
        await session._send_error(f"Unknown message type: {message_type}")

@router.post("/speech/synthesize")
async def synthesize_speech_endpoint(
    text: str,
    voice_name: str = "en-US-AriaNeural"
):
    """HTTP endpoint for speech synthesis."""
    try:
        audio_data = await azure_speech_service.text_to_speech(text, voice_name)
        
        if audio_data:
            return Response(
                content=audio_data,
                media_type="audio/wav",
                headers={
                    "Content-Disposition": "attachment; filename=speech.wav"
                }
            )
        else:
            raise HTTPException(status_code=500, detail="Speech synthesis failed")
            
    except Exception as e:
        logger.error(f"Speech synthesis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/speech/recognize")
async def recognize_speech_endpoint(
    audio_data: bytes,
    language: str = "en-US"
):
    """HTTP endpoint for speech recognition from audio file."""
    try:
        transcript = await azure_speech_service.speech_to_text_from_file(audio_data, language)
        
        return {
            "transcript": transcript,
            "language": language,
            "success": bool(transcript)
        }
        
    except Exception as e:
        logger.error(f"Speech recognition error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/speech/voices")
async def get_available_voices():
    """Get list of available Azure Speech voices."""
    # Common Azure Speech voices
    voices = [
        {
            "name": "en-US-AriaNeural",
            "language": "en-US",
            "gender": "Female",
            "description": "Aria - Natural, conversational"
        },
        {
            "name": "en-US-DavisNeural", 
            "language": "en-US",
            "gender": "Male",
            "description": "Davis - Warm, trustworthy"
        },
        {
            "name": "en-US-JennyNeural",
            "language": "en-US", 
            "gender": "Female",
            "description": "Jenny - Friendly, cheerful"
        },
        {
            "name": "en-US-GuyNeural",
            "language": "en-US",
            "gender": "Male", 
            "description": "Guy - Professional, clear"
        },
        {
            "name": "hi-IN-SwaraNeural",
            "language": "hi-IN",
            "gender": "Female",
            "description": "Swara - Hindi female voice"
        },
        {
            "name": "hi-IN-MadhurNeural",
            "language": "hi-IN",
            "gender": "Male",
            "description": "Madhur - Hindi male voice"
        }
    ]
    
    return {"voices": voices}

@router.get("/speech/languages")
async def get_supported_languages():
    """Get list of supported languages for speech recognition."""
    languages = [
        {"code": "en-US", "name": "English (US)"},
        {"code": "en-GB", "name": "English (UK)"},
        {"code": "hi-IN", "name": "Hindi (India)"},
        {"code": "es-ES", "name": "Spanish (Spain)"},
        {"code": "fr-FR", "name": "French (France)"},
        {"code": "de-DE", "name": "German (Germany)"},
        {"code": "ja-JP", "name": "Japanese (Japan)"},
        {"code": "ko-KR", "name": "Korean (Korea)"},
        {"code": "zh-CN", "name": "Chinese (Mandarin)"}
    ]
    
    return {"languages": languages}