import httpx
from typing import Optional
from app.core.config import settings

class DeepgramService:
    def __init__(self):
        self.api_key = settings.DEEPGRAM_API_KEY
        self.base_url = "https://api.deepgram.com/v1/speak"
        
    async def text_to_speech(
        self,
        text: str,
        voice_id: str = "aura-asteria-en",
        language: str = "en"
    ) -> bytes:
        """
        Convert text to speech using Deepgram TTS API
        
        Available voices:
        - aura-asteria-en (Female, Natural, Multilingual)
        - aura-arcas-en (Male, Professional, Clear)
        - aura-luna-en (Female, Warm, Friendly)
        - aura-orion-en (Male, Authoritative, Deep)
        """
        
        if not self.api_key:
            raise Exception("DEEPGRAM_API_KEY not found in environment variables")
        
        headers = {
            "Authorization": f"Token {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Deepgram TTS parameters
        params = {
            "model": voice_id,
            "encoding": "linear16",  # WAV format
            "sample_rate": 24000
        }
        
        payload = {
            "text": text
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.base_url,
                headers=headers,
                params=params,
                json=payload
            )
            
            if response.status_code != 200:
                raise Exception(f"Deepgram TTS failed: {response.status_code} - {response.text}")
            
            return response.content
    
    async def stream_text_to_speech(
        self,
        text: str,
        voice_id: str = "aura-asteria-en"
    ):
        """
        Stream text to speech for real-time applications
        """
        if not self.api_key:
            raise Exception("DEEPGRAM_API_KEY not found in environment variables")
        
        headers = {
            "Authorization": f"Token {self.api_key}",
            "Content-Type": "application/json"
        }
        
        params = {
            "model": voice_id,
            "encoding": "linear16",
            "sample_rate": 24000,
            "container": "none"
        }
        
        payload = {
            "text": text
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            async with client.stream(
                "POST",
                self.base_url,
                headers=headers,
                params=params,
                json=payload
            ) as response:
                if response.status_code != 200:
                    raise Exception(f"Deepgram TTS streaming failed: {response.status_code}")
                
                async for chunk in response.aiter_bytes():
                    yield chunk
