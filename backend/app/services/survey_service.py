"""
Survey service for generating business-specific customer feedback surveys
"""
import openai
from app.core.config import settings
from typing import List, Dict, Any
import logging
import json

logger = logging.getLogger(__name__)

class SurveyService:
    def __init__(self):
        openai.api_key = settings.OPENAI_API_KEY
    
    async def generate_survey_questions(
        self, 
        business_name: str,
        business_type: str,
        business_description: str,
        campaign_name: str,
        agent_script: str = ""
    ) -> List[Dict[str, str]]:
        """
        Generate 5 business-specific survey questions using LLM
        """
        
        try:
            # For now, use default questions since OpenAI key is not valid
            # TODO: Get valid OpenAI API key or use Azure OpenAI
            logger.info("Using default questions (OpenAI key not configured)")
            return self._get_default_questions(business_name, business_type)
            prompt = f"""You are a customer feedback expert. Generate exactly 5 survey questions for a business.

Business Details:
- Name: {business_name}
- Type: {business_type}
- Description: {business_description}
- Campaign: {campaign_name}
- Agent Script Context: {agent_script[:500] if agent_script else "Not available"}

Generate 5 questions that:
1. Ask about customer satisfaction with the service/product
2. Ask about what improvements they'd like to see
3. Ask about their experience with the business
4. Ask about likelihood to recommend
5. Ask for any additional feedback

Return ONLY a JSON array with this exact format:
[
  {{"question": "Question text here?", "type": "text"}},
  {{"question": "Question text here?", "type": "rating"}},
  {{"question": "Question text here?", "type": "text"}},
  {{"question": "Question text here?", "type": "rating"}},
  {{"question": "Question text here?", "type": "text"}}
]

Make questions specific to the business type and in simple, clear language.
"""
            
            response = openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a customer feedback expert. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON response
            if content.startswith("```json"):
                content = content.replace("```json", "").replace("```", "").strip()
            
            questions = json.loads(content)
            
            # Validate we have exactly 5 questions
            if len(questions) != 5:
                raise ValueError(f"Expected 5 questions, got {len(questions)}")
            
            return questions
            
        except Exception as e:
            logger.error(f"Error generating survey questions: {str(e)}")
            # Return default questions as fallback
            return self._get_default_questions(business_name, business_type)
    
    def _get_default_questions(self, business_name: str, business_type: str) -> List[Dict[str, str]]:
        """Fallback default questions"""
        return [
            {
                "question": f"How satisfied are you with {business_name}'s service?",
                "type": "rating"
            },
            {
                "question": f"What improvements would you like to see in our {business_type} services?",
                "type": "text"
            },
            {
                "question": "How was your overall experience with us?",
                "type": "text"
            },
            {
                "question": "How likely are you to recommend us to others? (1-10)",
                "type": "rating"
            },
            {
                "question": "Any additional feedback or suggestions?",
                "type": "text"
            }
        ]
    
    def create_google_form_url(self, survey_id: str, business_name: str) -> str:
        """
        Create custom survey form URL
        Returns URL to our own hosted survey form
        """
        # Return URL to our custom survey form
        # This will be accessible at /survey/form/{survey_id}
        from app.core.config import settings
        
        # Use the backend URL from settings or default to localhost
        base_url = getattr(settings, 'BACKEND_URL', 'http://localhost:8000')
        
        return f"{base_url}/survey/form/{survey_id}"
    
    async def save_survey_response(
        self,
        db,
        lead_id: str,
        agent_id: str,
        business_profile_id: str,
        responses: Dict[str, str]
    ) -> Dict[str, Any]:
        """Save survey response to database"""
        
        if db is None:
            return {"saved": False, "message": "Development mode - no database"}
        
        try:
            from datetime import datetime
            from bson import ObjectId
            
            survey_response = {
                "lead_id": lead_id,
                "agent_id": agent_id,
                "business_profile_id": business_profile_id,
                "responses": responses,
                "submitted_at": datetime.utcnow()
            }
            
            result = await db.survey_responses.insert_one(survey_response)
            
            # Update lead to mark survey completed
            await db.leads.update_one(
                {"_id": ObjectId(lead_id)},
                {"$set": {
                    "survey_completed": True,
                    "survey_completed_at": datetime.utcnow()
                }}
            )
            
            return {
                "saved": True,
                "survey_id": str(result.inserted_id),
                "message": "Survey response saved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error saving survey response: {str(e)}")
            return {"saved": False, "error": str(e)}

# Global instance
survey_service = SurveyService()
