from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

LeadStatus  = Literal["queued","calling","done","failed"]
LeadOutcome = Literal["interested","not_interested","callback","no_answer","voicemail"]

class LeadBase(BaseModel):
    name:  str
    phone: str
    city:  str = ""
    email: str = ""
    source: str = "manual"

class LeadScrapeRequest(BaseModel):
    query:     str
    source:    str = "google_maps"
    max_count: int = Field(100, ge=10, le=500)
    agent_id:  str

class LeadOut(LeadBase):
    id:           str
    agent_id:     str
    status:       LeadStatus
    outcome:      Optional[LeadOutcome]
    call_duration: Optional[str]
    sentiment:    Optional[str]
    created_at:   datetime


