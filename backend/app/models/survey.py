from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class SurveyQuestion(BaseModel):
    question: str
    question_type: str = "text"  # text, rating, multiple_choice

class SurveyTemplate(BaseModel):
    business_profile_id: str
    questions: List[SurveyQuestion]
    google_form_url: Optional[str] = None
    created_at: datetime = datetime.utcnow()

class SurveyResponse(BaseModel):
    lead_id: str
    agent_id: str
    business_profile_id: str
    responses: dict  # question -> answer mapping
    submitted_at: datetime = datetime.utcnow()

class SurveyGenerateRequest(BaseModel):
    business_profile_id: str
    agent_id: str
