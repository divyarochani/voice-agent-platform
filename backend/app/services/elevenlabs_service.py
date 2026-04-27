import httpx
from app.core.config import settings

async def tts_elevenlabs(text: str, voice_id: str, api_key: str = None) -> bytes:
    """Convert text to speech using ElevenLabs."""
    key = api_key or settings.ELEVENLABS_API_KEY
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {"xi-api-key": key, "Content-Type": "application/json"}
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        return resp.content

async def get_voices(api_key: str = None) -> list:
    key = api_key or settings.ELEVENLABS_API_KEY
    async with httpx.AsyncClient() as client:
        resp = await client.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": key})
        return resp.json().get("voices", [])
