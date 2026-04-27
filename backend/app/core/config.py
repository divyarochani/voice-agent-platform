from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # App
    APP_NAME: str = "Kainskep Agent AI"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB:  str = "voice-ai-platform"

    # Redis + Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT
    JWT_SECRET:    str = "dev-jwt-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7   # 7 days

    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_API_VERSION: str = "2025-01-01-preview"
    AZURE_OPENAI_MODEL: str = "gpt-4.1"

    # Azure OpenAI Realtime API / Voice Live API
    AZURE_VOICE_LIVE_RESOURCE: str = ""
    AZURE_VOICE_LIVE_API_KEY: str = ""
    AZURE_VOICE_LIVE_REGION: str = "southafricanorth"
    AZURE_VOICE_LIVE_API_VERSION: str = "2025-10-01"

    # BYOM (Bring Your Own Model) Configuration
    BYOM_MODE: str = "byom-foundry-serverless"
    BYOM_MODEL_ENDPOINT: str = ""
    BYOM_MODEL_API_KEY: str = ""
    BYOM_MODEL_NAME: str = "llama-3-3-70b-instruct"
    BYOM_MODEL_DEPLOYMENT: str = "llama-3-3-70b-instruct"
    USE_BYOM: bool = True
    
    # Legacy Azure OpenAI Realtime API settings (for backward compatibility)
    AZURE_OPENAI_REALTIME_BASE_URL: str = ""
    AZURE_OPENAI_REALTIME_API_VERSION: str = "2024-10-01-preview"
    AZURE_OPENAI_REALTIME_DEPLOYMENT: str = "gpt-realtime-mini"
    AZURE_OPENAI_REALTIME_API_KEY: str = ""
    AZURE_OPENAI_REALTIME_MODEL: str = "gpt-realtime-mini"

    # Llama 3.3 70B Instruct (Azure AI Foundry) - kept for reference
    AZURE_LLAMA_ENDPOINT: str = ""
    AZURE_LLAMA_API_KEY: str = ""
    AZURE_LLAMA_MODEL: str = "llama-3-3-70b-instruct"
    AZURE_LLAMA_DEPLOYMENT: str = "llama-3-3-70b-instruct"
    AZURE_LLAMA_API_VERSION: str = "2024-05-01-preview"

    # OpenAI (for TTS if needed)
    OPENAI_API_KEY: str = ""

    # ElevenLabs
    ELEVENLABS_API_KEY: str = ""

    # Twilio - Voice calls only
    TWILIO_ACCOUNT_SID:  str = ""
    TWILIO_AUTH_TOKEN:   str = ""
    TWILIO_PHONE_NUMBER: str = ""

    # Azure Communication Services Email
    AZURE_EMAIL_CONNECTION_STRING: str = ""
    AZURE_EMAIL_SENDER: str = ""

    # Azure Communication Services WhatsApp
    AZURE_COMMUNICATION_CONNECTION_STRING: str = ""
    AZURE_WHATSAPP_PHONE_NUMBER_ID: str = ""
    AZURE_WHATSAPP_CHANNEL_ID: str = ""

    # Azure Service Bus (for WhatsApp event processing)
    AZURE_SERVICE_BUS_CONNECTION_STRING: str = ""
    AZURE_SERVICE_BUS_QUEUE_NAME: str = "whatsapp-events"

    # BYOM (Bring Your Own Model) Configuration
    BYOM_MODE: str = "byom-foundry-serverless"
    BYOM_MODEL_ENDPOINT: str = ""
    BYOM_MODEL_API_KEY: str = ""
    BYOM_MODEL_NAME: str = "llama-3-3-70b-instruct"
    BYOM_MODEL_DEPLOYMENT: str = "llama-3-3-70b-instruct"
    
    # Azure Voice Live API (for BYOM)
    AZURE_VOICE_LIVE_RESOURCE: str = "kainskep-voice-agent"
    AZURE_VOICE_LIVE_API_KEY: str = ""
    AZURE_VOICE_LIVE_API_VERSION: str = "2025-10-01"
    
    USE_BYOM: bool = True

    # Deepgram (STT)
    DEEPGRAM_API_KEY: str = ""

    # Azure Speech Services (Live Speech Recognition & Synthesis)
    AZURE_SPEECH_KEY: str = ""
    AZURE_SPEECH_REGION: str = ""
    AZURE_SPEECH_ENDPOINT: str = ""

    # Cloudinary (image uploads)
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY:    str = ""
    CLOUDINARY_API_SECRET: str = ""

    # App URL (for Twilio webhooks)
    APP_URL: str = "http://localhost:8000"
    BACKEND_URL: str = "http://localhost:8000"

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"  # Allow extra fields from .env

settings = Settings()
