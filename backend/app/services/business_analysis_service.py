import json
from typing import List, Dict, Optional
from openai import AsyncOpenAI
from ..models.business_questionnaire import BusinessAnswer
from ..core.config import settings
from .llama_voice_service import llama_voice_service
import logging

logger = logging.getLogger(__name__)

class BusinessAnalysisService:
    def __init__(self):
        # Use Unified GPT Realtime Mini Service instead of separate Azure OpenAI client
        logger.info("Using Unified GPT Realtime Mini Service for business analysis")
        self.client = None  # Not needed anymore
    
    async def analyze_business_profile(self, answers: List[BusinessAnswer]) -> Dict:
        """
        Analyze business questionnaire answers using GPT-4 to extract insights
        """
        # Convert answers to a readable format for GPT
        answers_text = self._format_answers_for_analysis(answers)
        
        analysis_prompt = f"""
        Analyze the following business questionnaire responses and provide structured insights:

        {answers_text}

        Please provide a JSON response with the following structure:
        {{
            "industry_category": "Primary industry classification",
            "target_market_summary": "2-3 sentence summary of their ideal customer",
            "key_challenges": ["challenge1", "challenge2", "challenge3"],
            "business_size_estimate": "startup|small|medium|large",
            "sales_maturity": "early|developing|mature",
            "recommended_agent_types": ["agent_type1", "agent_type2"],
            "priority_use_cases": ["use_case1", "use_case2"],
            "estimated_monthly_leads": "number or range",
            "automation_readiness": "low|medium|high",
            "key_value_propositions": ["value1", "value2"],
            "competitive_advantages": ["advantage1", "advantage2"]
        }}

        Base your analysis on the actual responses provided. For recommended_agent_types, choose from:
        - "lead_qualification" - for businesses needing to qualify incoming leads
        - "appointment_setting" - for service-based businesses needing to book appointments  
        - "follow_up_nurturing" - for businesses with long sales cycles
        - "customer_support" - for businesses needing 24/7 customer service
        - "sales_outreach" - for businesses doing active prospecting
        - "event_promotion" - for businesses promoting events or webinars
        - "feedback_collection" - for businesses needing customer feedback
        """

        try:
            # Use unified service for business analysis
            messages = [
                {"role": "system", "content": "You are a business analyst expert at understanding business models and recommending AI automation solutions."},
                {"role": "user", "content": analysis_prompt}
            ]
            
            analysis_text = await unified_service.generate_text(messages, temperature=0.6)  # Use minimum temperature
            
            # Parse the JSON response
            try:
                analysis = json.loads(analysis_text)
                return analysis
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                logger.warning("Failed to parse JSON from analysis, using fallback")
                return self._create_fallback_analysis(answers)
                
        except Exception as e:
            logger.error(f"Error in business analysis: {e}")
            return self._create_fallback_analysis(answers)
    
    def _format_answers_for_analysis(self, answers: List[BusinessAnswer]) -> str:
        """Format answers in a readable way for GPT analysis"""
        
        questions_map = {
            1: "Business Industry & Services",
            2: "Ideal Customer Profile", 
            3: "Top 3 Business Challenges",
            4: "Current Lead Generation & Sales Process",
            5: "Average Deal Size & Sales Cycle",
            6: "Unique Value Proposition",
            7: "12-Month Business Goals",
            8: "Customer Communication Methods",
            9: "Marketing Budget & Allocation",
            10: "Success Metrics for AI Voice Solution"
        }
        
        formatted_text = ""
        for answer in answers:
            question_title = questions_map.get(answer.question_id, f"Question {answer.question_id}")
            formatted_text += f"\n{question_title}:\n{answer.answer}\n"
        
        return formatted_text
    
    def _create_fallback_analysis(self, answers: List[BusinessAnswer]) -> Dict:
        """Create a basic analysis if GPT analysis fails"""
        
        # Simple keyword-based analysis as fallback
        all_text = " ".join([answer.answer.lower() for answer in answers])
        
        # Basic industry detection
        industry_keywords = {
            "real estate": ["real estate", "property", "homes", "listings"],
            "healthcare": ["healthcare", "medical", "patients", "clinic"],
            "legal": ["legal", "law", "attorney", "lawyer"],
            "insurance": ["insurance", "policy", "claims", "coverage"],
            "automotive": ["automotive", "cars", "dealership", "vehicles"],
            "retail": ["retail", "store", "products", "customers"],
            "technology": ["software", "tech", "development", "IT"],
            "consulting": ["consulting", "advisory", "services", "expertise"]
        }
        
        detected_industry = "general"
        for industry, keywords in industry_keywords.items():
            if any(keyword in all_text for keyword in keywords):
                detected_industry = industry
                break
        
        return {
            "industry_category": detected_industry,
            "target_market_summary": "Analysis pending - please review responses manually",
            "key_challenges": ["Lead generation", "Customer acquisition", "Sales process optimization"],
            "business_size_estimate": "small",
            "sales_maturity": "developing", 
            "recommended_agent_types": ["lead_qualification", "follow_up_nurturing"],
            "priority_use_cases": ["Lead qualification", "Appointment setting"],
            "estimated_monthly_leads": "50-200",
            "automation_readiness": "medium",
            "key_value_propositions": ["Improved response time", "24/7 availability"],
            "competitive_advantages": ["AI-powered efficiency", "Personalized service"]
        }