from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime

CallStatus = Literal["initiated","ringing","in-progress","completed","failed","no-answer"]

class CallLogOut(BaseModel):
    id:               str
    lead_id:          str
    agent_id:         str
    twilio_call_sid:  Optional[str]
    status:           CallStatus
    duration:         Optional[int]
    recording_url:    Optional[str]
    transcript:       Optional[str]
    outcome:          Optional[str]
    created_at:       datetime
