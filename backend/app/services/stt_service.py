from deepgram import DeepgramClient, PrerecordedOptions
from app.core.config import settings

deepgram = DeepgramClient(settings.DEEPGRAM_API_KEY)

async def transcribe_audio_deepgram(audio_bytes: bytes, language: str = "hi") -> str:
    """Transcribe audio bytes to text using Deepgram."""
    try:
        options = PrerecordedOptions(model="nova-2", language=language, smart_format=True)
        response = deepgram.listen.prerecorded.v("1").transcribe_file(
            {"buffer": audio_bytes, "mimetype": "audio/wav"}, options
        )
        return response.results.channels[0].alternatives[0].transcript
    except Exception as e:
        print(f"Deepgram STT error: {e}")
        return ""

async def transcribe_audio_azure(audio_bytes: bytes, language: str = "English") -> str:
    """Transcribe audio bytes to text using Azure Speech Services."""
    try:
        from app.services.azure_speech_service import azure_speech_service
        return await azure_speech_service.speech_to_text(audio_bytes, language)
    except Exception as e:
        print(f"Azure STT error: {e}")
        return ""

async def transcribe_audio(audio_bytes: bytes, language: str = "English", engine: str = "azure_speech") -> str:
    """Transcribe audio bytes to text using specified engine."""
    if engine == "deepgram":
        # Map language for Deepgram
        deepgram_language = "hi" if language in ["Hindi", "Hinglish"] else "en"
        return await transcribe_audio_deepgram(audio_bytes, deepgram_language)
    else:  # Default to Azure Speech
        return await transcribe_audio_azure(audio_bytes, language)
