"""
Llama 3.3 70B + Azure Speech Services
Custom voice pipeline using open-source LLM with Azure STT/TTS
"""
import asyncio
import json
import logging
import httpx
from typing import Optional, Dict, Any, List
from app.core.config import settings
import azure.cognitiveservices.speech as speechsdk

logger = logging.getLogger(__name__)

class LlamaVoiceService:
    """
    Voice service using Llama 3.3 70B for conversation and Azure Speech for STT/TTS
    """
    
    def __init__(self):
        # Llama 3.3 70B configuration
        self.llama_endpoint = settings.AZURE_LLAMA_ENDPOINT
        self.llama_api_key = settings.AZURE_LLAMA_API_KEY
        self.llama_model = settings.AZURE_LLAMA_MODEL
        
        # Azure Speech Services configuration
        self.speech_key = settings.AZURE_SPEECH_KEY
        self.speech_region = settings.AZURE_SPEECH_REGION
        
        # Initialize speech config
        self.speech_config = speechsdk.SpeechConfig(
            subscription=self.speech_key,
            region=self.speech_region
        )
        
        # Set voice for TTS (Hindi/English)
        self.speech_config.speech_synthesis_voice_name = "hi-IN-SwaraNeural"  # Hindi voice
        
        logger.info("Llama Voice Service initialized")
    
    # ==================== TEXT GENERATION ====================
    
    async def generate_text(self, messages: List[Dict[str, str]], temperature: float = 0.7, language: str = "English") -> str:
        """
        Generate text response using Llama 3.3 70B
        """
        try:
            logger.info(f"🦙 Generating text with Llama 3.3 70B (language: {language})")
            
            # Prepare request for Llama
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.llama_api_key}"
            }
            
            payload = {
                "messages": messages,
                "temperature": temperature,
                "max_tokens": 500,
                "top_p": 0.9
            }
            
            # Azure AI Foundry uses /chat/completions directly
            endpoint_url = f"{self.llama_endpoint}/chat/completions?api-version={settings.AZURE_LLAMA_API_VERSION}"
            
            logger.info(f"🔗 Calling Llama endpoint: {endpoint_url}")
            logger.info(f"🔑 Using model: {self.llama_model}")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    endpoint_url,
                    headers=headers,
                    json=payload
                )
                
                logger.info(f"📡 Response status: {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    text = result["choices"][0]["message"]["content"]
                    logger.info(f"✅ Llama response: {text[:100]}...")
                    return text.strip()
                else:
                    logger.error(f"❌ Llama API error: {response.status_code} - {response.text}")
                    return self._get_fallback_response(messages, language)
                    
        except Exception as e:
            logger.error(f"❌ Error in generate_text: {e}")
            return self._get_fallback_response(messages, language)
    
    def _get_fallback_response(self, messages: List[Dict[str, str]], language: str) -> str:
        """Get fallback response when API fails"""
        if language.lower() in ["hindi", "hi", "hinglish"]:
            return "Main samjha. Main aapki madad kaise kar sakta hun?"
        else:
            return "I understand. How can I help you?"
    
    # ==================== SPEECH-TO-TEXT ====================
    
    async def speech_to_text(self, audio_data: bytes) -> str:
        """
        Convert speech to text using Azure Speech Services
        """
        try:
            # Create audio config from bytes
            audio_config = speechsdk.audio.AudioConfig(use_default_microphone=False)
            
            # Create speech recognizer
            speech_recognizer = speechsdk.SpeechRecognizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            
            # Recognize speech
            result = speech_recognizer.recognize_once()
            
            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                logger.info(f"🎤 Recognized: {result.text}")
                return result.text
            elif result.reason == speechsdk.ResultReason.NoMatch:
                logger.warning("⚠️ No speech recognized")
                return ""
            else:
                logger.error(f"❌ Speech recognition error: {result.reason}")
                return ""
                
        except Exception as e:
            logger.error(f"❌ STT error: {e}")
            return ""
    
    # ==================== TEXT-TO-SPEECH ====================
    
    async def text_to_speech(self, text: str, language: str = "Hindi") -> bytes:
        """
        Convert text to speech using Azure Speech Services
        """
        try:
            # Set voice based on language
            if language.lower() in ["english", "en"]:
                self.speech_config.speech_synthesis_voice_name = "en-US-JennyNeural"
            else:
                self.speech_config.speech_synthesis_voice_name = "hi-IN-SwaraNeural"
            
            # Create synthesizer
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config,
                audio_config=None  # Return audio data instead of playing
            )
            
            # Synthesize speech
            result = synthesizer.speak_text_async(text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                logger.info(f"🔊 TTS completed: {len(result.audio_data)} bytes")
                return result.audio_data
            else:
                logger.error(f"❌ TTS error: {result.reason}")
                return b""
                
        except Exception as e:
            logger.error(f"❌ TTS error: {e}")
            return b""
    
    # ==================== BUSINESS ANALYSIS ====================
    
    async def analyze_business(self, business_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze business information using Llama 3.3 70B
        """
        messages = [
            {
                "role": "system",
                "content": """You are a business analysis expert. Analyze the given business information and provide structured insights in JSON format.

Return a JSON object with these fields:
- business_type: Type of business
- target_audience: Target customers
- key_value_proposition: Main benefit/offer
- pain_points: List of customer problems this solves
- call_to_action: What action customer should take
- tone_recommendation: Recommended tone for communication"""
            },
            {
                "role": "user",
                "content": f"Analyze this business: {json.dumps(business_info)}"
            }
        ]
        
        response = await self.generate_text(messages, temperature=0.6, language="English")
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "business_type": "General Business",
                "target_audience": "General Customers",
                "key_value_proposition": response[:200],
                "pain_points": ["Customer needs solutions"],
                "call_to_action": "Contact us for more information",
                "tone_recommendation": "Professional and friendly"
            }
    
    async def generate_call_script(self, business_analysis: Dict[str, Any], language: str = "English") -> Dict[str, Any]:
        """
        Generate call script using Llama 3.3 70B with detailed offer information
        """
        lang_instruction = "Hindi/Hinglish mix" if language.lower() in ["hindi", "hi", "hinglish"] else "English"
        
        messages = [
            {
                "role": "system",
                "content": f"""You are a call script expert. Generate a DETAILED call script in {lang_instruction} based on the business analysis.

IMPORTANT INSTRUCTIONS:
1. Include COMPLETE offer details (pricing, discounts, features, benefits)
2. The script is a GUIDE - the AI agent should use its brain to respond naturally
3. Agent should answer general questions like "How are you?", "What's your name?" naturally
4. Agent should NEVER say "I am an AI" - always act as a human sales representative
5. Include specific offer details so agent can explain when asked

Return a JSON object with these fields:
- agent_name: A human name for the agent (e.g., "Priya", "Rahul")
- opening_line: First thing to say when call is answered
- introduction: Introduce the business and purpose
- offer_details: DETAILED description of the offer (pricing, discount, features, validity)
- value_proposition: Why this offer is beneficial
- objection_handling: List of responses to common objections
- closing_lines: List of different ways to close the call
- fallback_responses: List of what to say if customer is not interested
- general_responses: How to respond to "How are you?", "What's your name?" etc.

Make sure offer_details is VERY detailed with specific numbers, percentages, and features."""
            },
            {
                "role": "user",
                "content": f"Generate DETAILED call script with complete offer information for: {json.dumps(business_analysis)}"
            }
        ]
        
        response = await self.generate_text(messages, temperature=0.7, language=language)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            if language.lower() in ["hindi", "hi", "hinglish"]:
                return {
                    "agent_name": "Priya",
                    "opening_line": "Namaste! Main Priya bol rahi hun [Business Name] se.",
                    "introduction": "Hum aapke liye ek special offer lekar aaye hain.",
                    "offer_details": "Humara special offer hai - 20% discount on all products. Yeh offer sirf is month ke liye valid hai. Aapko premium quality products milenge best price mein.",
                    "value_proposition": response[:300] if response else "Yeh aapke liye bahut beneficial hoga.",
                    "objection_handling": ["Main samajh sakti hun aapki concern.", "Kya main aapko thoda aur detail mein bata sakti hun?"],
                    "closing_lines": ["Kya aap interested hain?", "Shall I send you more details?"],
                    "fallback_responses": ["Dhanyawad, aapka din shubh ho!"],
                    "general_responses": {
                        "how_are_you": "Main bilkul theek hun, dhanyawad! Aap kaise hain?",
                        "whats_your_name": "Mera naam Priya hai, main [Business Name] se hun."
                    }
                }
            else:
                return {
                    "agent_name": "Sarah",
                    "opening_line": "Hello! This is Sarah calling from [Business Name].",
                    "introduction": "We have a special offer for you today.",
                    "offer_details": "We're offering 20% discount on all our products this month. You'll get premium quality at the best price with free delivery.",
                    "value_proposition": response[:300] if response else "This is a great opportunity.",
                    "objection_handling": ["I understand your concern.", "Can I tell you a bit more about this?"],
                    "closing_lines": ["Are you interested?", "Shall I send you more details?"],
                    "fallback_responses": ["Thank you for your time!"],
                    "general_responses": {
                        "how_are_you": "I'm doing great, thank you! How are you?",
                        "whats_your_name": "My name is Sarah, I'm calling from [Business Name]."
                    }
                }

# Global instance
llama_voice_service = LlamaVoiceService()

# ==================== HELPER FUNCTIONS ====================

async def generate_business_script(business_info: Dict[str, Any], language: str = "English") -> str:
    """Generate complete business call script using Llama"""
    try:
        logger.info(f"🦙 Generating business script with Llama (language: {language})")
        
        # Analyze business
        analysis = await llama_voice_service.analyze_business(business_info)
        logger.info(f"✅ Business analysis completed")
        
        # Generate script
        script_data = await llama_voice_service.generate_call_script(analysis, language)
        logger.info(f"✅ Script generated")
        
        # Format as readable script
        script = f"""
AGENT NAME: {script_data.get('agent_name', 'Agent')}

OPENING: {script_data.get('opening_line', 'Hello!')}

INTRODUCTION: {script_data.get('introduction', 'We have a special offer for you.')}

OFFER DETAILS: {script_data.get('offer_details', 'Special offer available.')}

VALUE PROPOSITION: {script_data.get('value_proposition', 'This will benefit you greatly.')}

OBJECTION HANDLING:
{chr(10).join(f"- {obj}" for obj in script_data.get('objection_handling', ['I understand your concern.']))}

CLOSING OPTIONS:
{chr(10).join(f"- {close}" for close in script_data.get('closing_lines', ['Are you interested?']))}

FALLBACK RESPONSES:
{chr(10).join(f"- {fallback}" for fallback in script_data.get('fallback_responses', ['Thank you for your time.']))}

GENERAL RESPONSES:
- How are you? → {script_data.get('general_responses', {}).get('how_are_you', 'I am fine, thank you!')}
- What's your name? → {script_data.get('general_responses', {}).get('whats_your_name', 'My name is Agent.')}

IMPORTANT INSTRUCTIONS FOR AI:
1. Use this script as a GUIDE, not a rigid template
2. Answer customer questions naturally using your knowledge
3. If customer asks about the offer, explain the OFFER DETAILS section
4. Respond to general questions (How are you, What's your name) naturally
5. NEVER say "I am an AI" - you are {script_data.get('agent_name', 'a sales representative')}
6. Stay on topic - only discuss business-related matters
7. Be conversational and adapt to customer responses
        """.strip()
        
        return script
        
    except Exception as e:
        logger.error(f"❌ Error generating business script: {e}")
        
        if language.lower() in ["hindi", "hi", "hinglish"]:
            return f"""
AGENT NAME: Priya

OPENING: Namaste! Main Priya bol rahi hun {business_info.get('name', 'Business')} se.

INTRODUCTION: Hum aapke liye ek special offer lekar aaye hain.

OFFER DETAILS: Humara special offer hai - best quality products with great discounts. Limited time offer!

VALUE PROPOSITION: Yeh aapke liye bahut beneficial hoga.

GENERAL RESPONSES:
- How are you? → Main bilkul theek hun, dhanyawad! Aap kaise hain?
- What's your name? → Mera naam Priya hai.

IMPORTANT: Use your brain to answer questions naturally. You are Priya, a sales representative.
            """.strip()
        else:
            return f"""
AGENT NAME: Sarah

OPENING: Hello! This is Sarah calling from {business_info.get('name', 'Business')}.

INTRODUCTION: We have a special offer for you today.

OFFER DETAILS: We're offering premium quality products with exclusive discounts. Limited time offer!

VALUE PROPOSITION: This is a great opportunity for you.

GENERAL RESPONSES:
- How are you? → I'm doing great, thank you! How are you?
- What's your name? → My name is Sarah.

IMPORTANT: Use your brain to answer questions naturally. You are Sarah, a sales representative.
            """.strip()
