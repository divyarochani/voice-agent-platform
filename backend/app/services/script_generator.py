import instructor
from openai import AsyncOpenAI
from pydantic import BaseModel, Field
from typing import List, Optional
# from langchain.chains import SequentialChain, LLMChain
# from langchain.prompts import PromptTemplate
# from langchain_openai import AzureChatOpenAI
from app.core.config import settings
from app.services.byom_voice_service import byom_voice_service, generate_business_script_byom
import httpx
import json
import logging

logger = logging.getLogger(__name__)

# Use unified service instead of separate Azure OpenAI clients
try:
    # Keep instructor client as fallback, but prefer unified service
    instructor_client = None
    logger.info("Using Unified GPT Realtime Mini Service for all operations")
except Exception as e:
    logger.warning(f"Unified service initialization: {e}")
    instructor_client = None

# Pydantic models for structured output
class BusinessAnalysis(BaseModel):
    """Analysis of business and campaign goal"""
    business_type: str = Field(description="Type of business (e.g., Footwear, Education, Food)")
    target_audience: str = Field(description="Who are the target customers")
    key_value_proposition: str = Field(description="Main benefit or offer")
    pain_points: List[str] = Field(description="Customer problems this business solves")
    call_to_action: str = Field(description="What action should the customer take")
    tone_recommendation: str = Field(description="Recommended tone for this business")

class CallScript(BaseModel):
    """Structured call script with different sections"""
    opening_line: str = Field(description="First thing to say when call is answered")
    introduction: str = Field(description="Introduce the business and purpose")
    value_proposition: str = Field(description="Present the main offer/benefit")
    objection_handling: List[str] = Field(description="Responses to common objections")
    closing_lines: List[str] = Field(description="Different ways to close the call")
    fallback_responses: List[str] = Field(description="What to say if customer is not interested")

# LangChain setup - using unified service instead
try:
    # Disable LangChain setup, use unified service
    llm = None
    sequential_chain = None
    logger.info("LangChain disabled - using Unified GPT Realtime Mini Service")
except Exception as e:
    logger.warning(f"LangChain setup: {e}")
    llm = None
    sequential_chain = None

async def generate_script(biz_name: str, biz_type: str, campaign: str, goal: str, 
                         language: str = "English", tone: str = "Friendly") -> str:
    """
    Enhanced script generation using Unified GPT Realtime Mini Service
    """
    try:
        logger.info(f"🔥 SCRIPT GENERATION DEBUG:")
        logger.info(f"   Business: '{biz_name}' ({biz_type})")
        logger.info(f"   Campaign: {campaign}")
        logger.info(f"   Goal: {goal}")
        logger.info(f"   Language: '{language}' (type: {type(language)})")
        logger.info(f"   Tone: {tone}")
        
        # Validate business name
        if not biz_name or biz_name.strip() == "":
            logger.warning("Empty business name provided, using fallback")
            biz_name = "Your Business"
        
        # Clean business name
        biz_name = biz_name.strip()
        logger.info(f"Using business name: '{biz_name}'")
        
        # Use unified service for script generation
        business_info = {
            "name": biz_name,
            "type": biz_type,
            "campaign": campaign,
            "goal": goal,
            "language": language,
            "tone": tone
        }
        
        logger.info(f"🔥 Calling generate_business_script_byom with language: '{language}'")
        script = await generate_business_script_byom(business_info, language)
        logger.info(f"🔥 Generated script preview: {script[:100]}...")
        
        # Aggressive business name replacement
        script = replace_incorrect_business_names(script, biz_name)
        
        # Final safety check - if script still contains "westside", force replace
        if "westside" in script.lower():
            logger.warning(f"Script still contains 'westside', force replacing with '{biz_name}'")
            script = script.replace("westside", biz_name)
            script = script.replace("Westside", biz_name)
            script = script.replace("WESTSIDE", biz_name)
        
        # Validate the final script
        if biz_name.lower() not in script.lower():
            logger.warning(f"Business name '{biz_name}' not found in script, adding it")
            # If business name is missing, fix the greeting line
            lines = script.split('\n')
            for i, line in enumerate(lines):
                if 'calling from' in line.lower() or 'this is' in line.lower():
                    lines[i] = f"Hi {{customer_name}}, this is calling from {biz_name}. How are you today?"
                    break
            script = '\n'.join(lines)
        
        logger.info(f"Final script generated with business name: '{biz_name}'")
        logger.info(f"Final script preview: {script[:150]}...")
        return script
            
    except Exception as e:
        logger.error(f"Script generation failed: {str(e)}")
        return create_fallback_script(biz_name, biz_type, campaign, goal, language, tone)

def replace_incorrect_business_names(script: str, correct_name: str) -> str:
    """Aggressively replace any incorrect business names with the correct one"""
    
    logger.info(f"Replacing business names in script with: '{correct_name}'")
    
    # List of common incorrect names that AI might use
    incorrect_names = [
        "westside", "Westside", "WESTSIDE",
        "demo business", "Demo Business", "DEMO BUSINESS",
        "techsolutions", "TechSolutions", "Tech Solutions",
        "sample company", "Sample Company", "SAMPLE COMPANY",
        "your company", "Your Company", "YOUR COMPANY",
        "abc company", "ABC Company", "ABC COMPANY",
        "test business", "Test Business", "TEST BUSINESS",
        "example business", "Example Business", "EXAMPLE BUSINESS",
        "the company", "The Company", "THE COMPANY"
    ]
    
    original_script = script
    
    # Replace all incorrect names
    for incorrect in incorrect_names:
        if incorrect in script:
            logger.info(f"Found '{incorrect}' in script, replacing with '{correct_name}'")
            script = script.replace(incorrect, correct_name)
    
    # Also replace in common patterns with case-insensitive matching
    import re
    
    # Pattern: "from [business_name]"
    script = re.sub(r'\bfrom\s+westside\b', f'from {correct_name}', script, flags=re.IGNORECASE)
    script = re.sub(r'\bat\s+westside\b', f'at {correct_name}', script, flags=re.IGNORECASE)
    script = re.sub(r'\bof\s+westside\b', f'of {correct_name}', script, flags=re.IGNORECASE)
    
    # Pattern: "westside offers" -> "{business_name} offers"
    script = re.sub(r'\bwestside\s+offers\b', f'{correct_name} offers', script, flags=re.IGNORECASE)
    script = re.sub(r'\bwestside\s+has\b', f'{correct_name} has', script, flags=re.IGNORECASE)
    
    if script != original_script:
        logger.info("Script modified during business name replacement")
    
    return script

def force_fix_business_name(script: str, correct_name: str) -> str:
    """Nuclear option - completely rewrite parts of script if business name is wrong"""
    
    logger.info(f"Force fixing business name to: '{correct_name}'")
    
    lines = script.split('\n')
    fixed_lines = []
    
    for line in lines:
        # Fix greeting line
        if ('calling from' in line.lower() or 'this is' in line.lower()) and 'westside' in line.lower():
            fixed_lines.append(f"Hi {{customer_name}}, this is calling from {correct_name}. How are you today?")
            logger.info("Fixed greeting line")
        # Fix any line mentioning westside
        elif 'westside' in line.lower() and not line.strip().startswith('//'):
            # Replace westside with correct business name in the line
            import re
            fixed_line = re.sub(r'\bwestside\b', correct_name, line, flags=re.IGNORECASE)
            fixed_lines.append(fixed_line)
            logger.info(f"Fixed line: {line[:50]}...")
        else:
            fixed_lines.append(line)
    
    return '\n'.join(fixed_lines)

async def generate_advanced_script(biz_name: str, biz_type: str, campaign: str, goal: str, 
                                 language: str, tone: str) -> str:
    """Generate script using advanced methods (fallback)"""
    
    try:
        # Use unified service as fallback
        business_info = {
            "name": biz_name,
            "type": biz_type,
            "campaign": campaign,
            "goal": goal,
            "language": language,
            "tone": tone
        }
        
        return await generate_business_script_byom(business_info, language)
        
    except Exception as e:
        logger.error(f"Advanced script generation failed: {e}")
        return create_fallback_script(biz_name, biz_type, campaign, goal, language, tone)

async def generate_basic_script(biz_name: str, biz_type: str, campaign: str, goal: str, 
                              language: str, tone: str) -> str:
    """Generate basic script using unified service"""
    
    try:
        business_info = {
            "name": biz_name,
            "type": biz_type,
            "campaign": campaign,
            "goal": goal,
            "language": language,
            "tone": tone
        }
        
        return await generate_business_script_byom(business_info, language)
        
    except Exception as e:
        logger.error(f"Basic script generation failed: {e}")
        return create_fallback_script(biz_name, biz_type, campaign, goal, language, tone)

def create_fallback_script(biz_name: str, biz_type: str, campaign: str, goal: str, 
                          language: str, tone: str) -> str:
    """Create a fallback script when all else fails"""
    
    if language in ["Hindi", "Hinglish"]:
        return f"""
Namaste! Main {biz_name} se bol raha hun.

Aapko ek special offer ke baare mein batana chahta tha jo sirf aaj ke liye hai.

Hum {biz_type} mein specialize karte hain aur aapke liye kuch exclusive deals hain.

Kya aap 2 minute sun sakte hain? Yeh aapke liye bahut beneficial ho sakta hai.

Agar aap interested nahi hain, toh koi baat nahi. Have a great day!
        """.strip()
    else:
        return f"""
Hello! This is calling from {biz_name}.

I wanted to tell you about a special offer that's available just for today.

We specialize in {biz_type} and have some exclusive deals for you.

Can you spare 2 minutes to hear about this? It could be very beneficial for you.

If you're not interested, no problem at all. Have a great day!
        """.strip()

# Legacy function for backward compatibility
async def generate_script_with_gpt(business_name: str, business_type: str, 
                                 campaign_goal: str, language: str = "English") -> str:
    """Legacy function - redirects to new unified service"""
    return await generate_script(business_name, business_type, campaign_goal, 
                               campaign_goal, language, "Friendly")