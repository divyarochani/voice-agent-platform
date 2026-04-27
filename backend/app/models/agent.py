from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

AgentStatus = Literal["pending","ready","running","paused","completed"]
VoiceEngine = Literal["openai_tts","elevenlabs","deepgram","azure_speech"]

class CallSchedule(BaseModel):
    start_time: str = "09:00"
    end_time:   str = "20:00"
    timezone:   str = "Asia/Kolkata"

class AgentCreate(BaseModel):
    campaign_name: str = Field(..., min_length=2)
    goal_text:     str = Field(..., min_length=10)
    language:      str = "English"
    tone:          str = "Friendly"
    voice_engine:  VoiceEngine = "azure_speech"
    voice_id:      Optional[str] = "hi-IN-SwaraNeural"
    call_schedule: CallSchedule = Field(default_factory=CallSchedule)  # Make it optional with default

class AgentOut(BaseModel):
    id:              str
    agent_id:        str
    user_id:         str
    campaign_name:   str
    goal_text:       str
    script:          str
    language:        str
    tone:            str
    voice_engine:    VoiceEngine
    voice_id:        Optional[str]
    status:          AgentStatus
    total_leads:     int
    retry_count:     int
    fallback_channel:str
    created_at:      datetime
    launched_at:     Optional[datetime]
