from fastapi import APIRouter, HTTPException, Body
from fastapi.responses import Response
from app.services.deepgram_service import DeepgramService
from app.core.config import settings
from pydantic import BaseModel
from typing import Optional
import logging

router = APIRouter(prefix="/api/voice", tags=["voice"])
logger = logging.getLogger(__name__)

class VoicePreviewRequest(BaseModel):
    text: Optional[str] = None

@router.get("/test-config")
async def test_config():
    """Test if Deepgram API key is loaded"""
    return {
        "deepgram_key_loaded": bool(settings.DEEPGRAM_API_KEY),
        "deepgram_key_length": len(settings.DEEPGRAM_API_KEY) if settings.DEEPGRAM_API_KEY else 0,
        "deepgram_key_preview": settings.DEEPGRAM_API_KEY[:10] if settings.DEEPGRAM_API_KEY else "NOT_FOUND"
    }

@router.get("/preview/{voice_id}")
async def get_voice_preview(voice_id: str):
    """
    Get voice preview audio from Deepgram (GET method for default preview)
    """
    return await generate_voice_preview(voice_id, None)

@router.post("/preview/{voice_id}")
async def post_voice_preview(voice_id: str, request: VoicePreviewRequest):
    """
    Get voice preview audio with custom text (POST method)
    Automatically detects engine based on voice_id format
    """
    # Detect engine based on voice_id format
    if voice_id.startswith('aura-'):
        engine = 'deepgram'
    elif '-' in voice_id and ('Neural' in voice_id or 'Standard' in voice_id):
        engine = 'azure_speech'
    else:
        engine = 'deepgram'  # default
    
    return await generate_voice_preview(voice_id, request.text, engine)

async def generate_voice_preview(voice_id: str, custom_text: Optional[str] = None, engine: str = 'deepgram'):
    """
    Generate voice preview audio
    
    Deepgram voice IDs:
    - aura-asteria-en (Female, Natural)
    - aura-arcas-en (Male, Professional)
    - aura-luna-en (Female, Warm)
    - aura-orion-en (Male, Deep)
    
    Azure Speech voice IDs:
    - hi-IN-SwaraNeural (Female, Hindi)
    - hi-IN-MadhurNeural (Male, Hindi)
    - en-US-AriaNeural (Female, English)
    - en-US-GuyNeural (Male, English)
    """
    try:
        # Use custom text if provided, otherwise use default preview text
        if custom_text:
            text = custom_text
        else:
            # Default preview texts based on voice
            preview_texts = {
                # Deepgram voices
                "aura-asteria-en": "Hello! I am Aura Asteria. I can speak naturally in multiple languages with a clear and pleasant voice.",
                "aura-arcas-en": "Hello! I am Aura Arcas. My voice is professional, clear, and perfect for business communications.",
                "aura-luna-en": "Hello! I am Aura Luna. My voice is warm, friendly, and great for conversational interactions.",
                "aura-orion-en": "Hello! I am Aura Orion. My voice is authoritative, deep, and ideal for professional presentations.",
                # Azure Speech voices
                "hi-IN-SwaraNeural": "नमस्ते! मैं स्वरा हूं। मैं हिंदी में स्वाभाविक रूप से बोल सकती हूं।",
                "hi-IN-MadhurNeural": "नमस्ते! मैं मधुर हूं। मेरी आवाज़ स्पष्ट और पेशेवर है।",
                "en-US-AriaNeural": "Hello! I am Aria. My voice is friendly and perfect for customer interactions.",
                "en-US-GuyNeural": "Hello! I am Guy. My voice is professional and clear for business communications."
            }
            text = preview_texts.get(voice_id, "Hello! This is a voice preview.")
        
        # Generate audio using appropriate engine
        if engine == 'azure_speech':
            from app.services.tts_service import text_to_speech_azure
            audio_data = await text_to_speech_azure(text, voice_id, "Hindi" if "hi-IN" in voice_id else "English")
        else:
            # Use Deepgram
            from app.services.deepgram_service import DeepgramService
            deepgram = DeepgramService()
            audio_data = await deepgram.text_to_speech(text, voice_id)
        
        # Return audio as WAV file
        return Response(
            content=audio_data,
            media_type="audio/wav",
            headers={
                "Content-Disposition": f"inline; filename=preview_{voice_id}.wav",
                "Cache-Control": "no-cache"  # Don't cache custom previews
            }
        )
        
    except Exception as e:
        logger.error(f"Voice preview error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate voice preview: {str(e)}")
