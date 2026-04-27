from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from bson import ObjectId

class BusinessAnswer(BaseModel):
    question_id: int = Field(alias="questionId")
    answer: str
    
    model_config = {
        "populate_by_name": True
    }

class BusinessQuestionnaire(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    user_id: str
    business_id: Optional[str] = None
    answers: List[BusinessAnswer]
    completed_at: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {
        "populate_by_name": True,
        "json_encoders": {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }
    }

class BusinessQuestionnaireCreate(BaseModel):
    answers: List[BusinessAnswer]

class BusinessQuestionnaireResponse(BaseModel):
    id: str
    user_id: str = Field(alias="userId")
    business_id: Optional[str] = Field(None, alias="businessId")
    answers: List[BusinessAnswer]
    completed_at: datetime = Field(alias="completedAt")
    created_at: datetime = Field(alias="createdAt")
    
    # Business insights generated from answers (with camelCase aliases)
    industry_category: Optional[str] = Field(None, alias="industryCategory")
    target_market_summary: Optional[str] = Field(None, alias="targetMarketSummary")
    key_challenges: Optional[List[str]] = Field(None, alias="keyChallenges")
    recommended_agent_types: Optional[List[str]] = Field(None, alias="recommendedAgentTypes")
    business_size_estimate: Optional[str] = Field(None, alias="businessSizeEstimate")
    sales_maturity: Optional[str] = Field(None, alias="salesMaturity")
    priority_use_cases: Optional[List[str]] = Field(None, alias="priorityUseCases")
    estimated_monthly_leads: Optional[str] = Field(None, alias="estimatedMonthlyLeads")
    automation_readiness: Optional[str] = Field(None, alias="automationReadiness")
    key_value_propositions: Optional[List[str]] = Field(None, alias="keyValuePropositions")
    competitive_advantages: Optional[List[str]] = Field(None, alias="competitiveAdvantages")
    
    # SWOT Analysis
    swot_strengths: Optional[List[str]] = Field(None, alias="swotStrengths")
    swot_weaknesses: Optional[List[str]] = Field(None, alias="swotWeaknesses")
    swot_opportunities: Optional[List[str]] = Field(None, alias="swotOpportunities")
    swot_threats: Optional[List[str]] = Field(None, alias="swotThreats")
    
    model_config = {
        "populate_by_name": True,
        "json_encoders": {
            datetime: lambda v: v.isoformat()
        }
    }