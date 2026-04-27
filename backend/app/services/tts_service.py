from openai import AsyncOpenAI
from app.core.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

async def text_to_speech_openai(text: str, voice: str = "alloy") -> bytes:
    """Convert text to speech using OpenAI TTS."""
    response = await client.audio.speech.create(
        model="tts-1", voice=voice, input=text
    )
    return response.content

async def text_to_speech_azure(text: str, voice_name: str = "en-US-AriaNeural", language: str = "English") -> bytes:
    """Convert text to speech using Azure Speech Services."""
    from app.services.azure_speech_service import azure_speech_service
    return await azure_speech_service.text_to_speech(text, voice_name, language)

async def text_to_speech_deepgram(text: str, voice_id: str = "aura-asteria-en", language: str = "en") -> bytes:
    """Convert text to speech using Deepgram TTS."""
    from app.services.deepgram_service import DeepgramService
    deepgram = DeepgramService()
    return await deepgram.text_to_speech(text, voice_id, language)

async def text_to_speech(text: str, engine: str = "azure_speech", voice_id: str = None, language: str = "English") -> bytes:
    """Main TTS function with support for multiple engines."""
    if engine == "deepgram":
        return await text_to_speech_deepgram(text, voice_id or "aura-asteria-en", language)
    elif engine == "elevenlabs" and voice_id:
        from app.services.elevenlabs_service import tts_elevenlabs
        return await tts_elevenlabs(text, voice_id)
    elif engine == "openai_tts":
        return await text_to_speech_openai(text, voice_id or "alloy")
    else:  # Default to Azure Speech
        return await text_to_speech_azure(text, voice_id or "en-US-AriaNeural", language)
