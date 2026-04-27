"""
Live Transcript Generation Service using GPT Realtime API
Provides real-time STT, conversation processing, and TTS with live transcript generation
"""
import asyncio
import json
import base64
import logging
from typing import Optional, Dict, Any, Callable, List
from datetime import datetime
from app.services.realtime_service import RealtimeVoiceService
from app.core.database import get_sync_db
from bson import ObjectId

logger = logging.getLogger(__name__)

class LiveTranscriptGenerator:
    """
    Generates live transcripts during voice calls using GPT Realtime API
    Handles both STT (Speech-to-Text) and TTS (Text-to-Speech) with real-time processing
    """
    
    def __init__(self):
        self.active_sessions = {}  # Store active transcript sessions
        self.transcript_callbacks = {}  # Callbacks for real-time transcript updates
        
    async def start_live_transcript_session(self, 
                                          call_sid: str, 
                                          agent_id: str, 
                                          lead_id: str,
                                          transcript_callback: Optional[Callable] = None):
        """
        Start a live transcript generation session
        
        Args:
            call_sid: Unique call identifier
            agent_id: Agent performing the call
            lead_id: Lead being called
            transcript_callback: Function to call with live transcript updates
        """
        try:
            # Get agent and lead data
            db = get_sync_db()
            if db is None:
                logger.error("Database not available for transcript session")
                return None
                
            agent = db.agents.find_one({"agent_id": agent_id})
            lead = db.leads.find_one({"_id": ObjectId(lead_id)})
            
            if not agent or not lead:
                logger.error(f"Agent or lead not found for transcript: {agent_id}, {lead_id}")
                return None
            
            # Create Realtime API connection
            realtime_service = RealtimeVoiceService()
            connected = await realtime_service.connect()
            
            if not connected:
                logger.error("Failed to connect to Realtime API for transcript generation")
                return None
            
            # Configure session for transcript generation
            script = agent.get("script", "")
            language = agent.get("language", "Hindi")
            business_name = agent.get("business_name", "our business")
            
            # Enhanced instructions for better transcript generation
            enhanced_instructions = f"""You are an AI agent for {business_name} generating live transcripts.

Your script: {script}

TRANSCRIPT GENERATION GUIDELINES:
- Provide clear, natural responses in {language}
- Generate detailed conversation summaries
- Track customer sentiment and interest level
- Identify key conversation points and outcomes
- Maintain conversation flow and context
- Be conversational but professional
- Keep responses concise for phone calls (max 2-3 sentences)
- Always end with a clear next step or question

CONVERSATION TRACKING:
- Note customer responses and reactions
- Track interest level (high/medium/low/none)
- Identify objections or concerns
- Record contact preferences
- Note any specific requirements or questions

Lead Information:
- Name: {lead.get('name', 'Customer')}
- Phone: {lead.get('phone', 'Unknown')}
- City: {lead.get('city', 'Unknown')}

Remember to personalize the conversation and maintain a helpful, professional tone."""

            await realtime_service.configure_session(enhanced_instructions, language)
            
            # Initialize transcript session
            session_data = {
                "realtime_service": realtime_service,
                "agent_id": agent_id,
                "lead_id": lead_id,
                "agent": agent,
                "lead": lead,
                "start_time": datetime.utcnow(),
                "live_transcript": [],
                "conversation_summary": "",
                "customer_sentiment": "neutral",
                "interest_level": "unknown",
                "key_points": [],
                "next_steps": [],
                "call_outcome": "in_progress"
            }
            
            self.active_sessions[call_sid] = session_data
            
            if transcript_callback:
                self.transcript_callbacks[call_sid] = transcript_callback
            
            # Start listening for real-time events
            asyncio.create_task(self._listen_for_transcript_events(call_sid))
            
            logger.info(f"Started live transcript session for call {call_sid}")
            return session_data
            
        except Exception as e:
            logger.error(f"Error starting live transcript session: {e}")
            return None
    
    async def _listen_for_transcript_events(self, call_sid: str):
        """Listen for real-time events and generate live transcripts"""
        if call_sid not in self.active_sessions:
            return
        
        session = self.active_sessions[call_sid]
        realtime_service = session["realtime_service"]
        
        try:
            # Set up event handlers for live transcript generation
            await realtime_service.listen_for_responses(
                on_audio=lambda audio: self._handle_audio_for_transcript(call_sid, audio),
                on_text=lambda text: self._handle_text_for_transcript(call_sid, text),
                on_transcript=lambda transcript: self._handle_user_speech_transcript(call_sid, transcript)
            )
            
        except Exception as e:
            logger.error(f"Error in transcript event listener: {e}")
    
    def _handle_audio_for_transcript(self, call_sid: str, audio_data: bytes):
        """Handle audio data for transcript generation"""
        if call_sid not in self.active_sessions:
            return
        
        # Audio is processed by the Realtime API for TTS
        # We can add audio analysis here if needed
        logger.debug(f"Processing audio for transcript in call {call_sid}")
    
    def _handle_text_for_transcript(self, call_sid: str, text_delta: str):
        """Handle AI response text for live transcript"""
        if call_sid not in self.active_sessions:
            return
        
        session = self.active_sessions[call_sid]
        
        # Add AI response to live transcript
        current_time = datetime.utcnow()
        transcript_entry = {
            "timestamp": current_time,
            "speaker": "AI_Agent",
            "text": text_delta,
            "type": "ai_response"
        }
        
        session["live_transcript"].append(transcript_entry)
        
        # Call transcript callback for real-time updates
        if call_sid in self.transcript_callbacks:
            self.transcript_callbacks[call_sid](transcript_entry)
        
        logger.debug(f"Added AI response to transcript: {text_delta}")
    
    def _handle_user_speech_transcript(self, call_sid: str, transcript: str):
        """Handle user speech transcript from STT"""
        if call_sid not in self.active_sessions:
            return
        
        session = self.active_sessions[call_sid]
        
        # Add customer speech to live transcript
        current_time = datetime.utcnow()
        transcript_entry = {
            "timestamp": current_time,
            "speaker": "Customer",
            "text": transcript,
            "type": "customer_speech"
        }
        
        session["live_transcript"].append(transcript_entry)
        
        # Analyze customer sentiment and interest
        self._analyze_customer_response(call_sid, transcript)
        
        # Call transcript callback for real-time updates
        if call_sid in self.transcript_callbacks:
            self.transcript_callbacks[call_sid](transcript_entry)
        
        logger.info(f"Customer speech transcribed: {transcript}")
    
    def _analyze_customer_response(self, call_sid: str, transcript: str):
        """Analyze customer response for sentiment and interest level"""
        if call_sid not in self.active_sessions:
            return
        
        session = self.active_sessions[call_sid]
        
        # Simple sentiment analysis (can be enhanced with ML models)
        positive_keywords = ["interested", "yes", "good", "great", "sure", "okay", "haan", "achha", "theek"]
        negative_keywords = ["not interested", "no", "busy", "later", "nahi", "mat karo", "band karo"]
        
        transcript_lower = transcript.lower()
        
        # Update sentiment
        if any(keyword in transcript_lower for keyword in positive_keywords):
            session["customer_sentiment"] = "positive"
            session["interest_level"] = "high"
        elif any(keyword in transcript_lower for keyword in negative_keywords):
            session["customer_sentiment"] = "negative"
            session["interest_level"] = "low"
        else:
            session["customer_sentiment"] = "neutral"
            if session["interest_level"] == "unknown":
                session["interest_level"] = "medium"
        
        # Extract key points
        if len(transcript) > 10:  # Only meaningful responses
            session["key_points"].append({
                "timestamp": datetime.utcnow(),
                "point": transcript,
                "sentiment": session["customer_sentiment"]
            })
    
    async def send_audio_for_transcript(self, call_sid: str, audio_data: bytes):
        """Send audio data to Realtime API for processing"""
        if call_sid not in self.active_sessions:
            logger.error(f"No active transcript session for call {call_sid}")
            return
        
        session = self.active_sessions[call_sid]
        realtime_service = session["realtime_service"]
        
        try:
            await realtime_service.send_audio(audio_data)
        except Exception as e:
            logger.error(f"Error sending audio for transcript: {e}")
    
    async def commit_audio_for_transcript(self, call_sid: str):
        """Commit audio buffer and trigger AI response generation"""
        if call_sid not in self.active_sessions:
            logger.error(f"No active transcript session for call {call_sid}")
            return
        
        session = self.active_sessions[call_sid]
        realtime_service = session["realtime_service"]
        
        try:
            await realtime_service.commit_audio()
        except Exception as e:
            logger.error(f"Error committing audio for transcript: {e}")
    
    def get_live_transcript(self, call_sid: str) -> Optional[Dict[str, Any]]:
        """Get current live transcript for a call"""
        if call_sid not in self.active_sessions:
            return None
        
        session = self.active_sessions[call_sid]
        
        return {
            "call_sid": call_sid,
            "agent_id": session["agent_id"],
            "lead_id": session["lead_id"],
            "start_time": session["start_time"],
            "duration": (datetime.utcnow() - session["start_time"]).total_seconds(),
            "live_transcript": session["live_transcript"],
            "customer_sentiment": session["customer_sentiment"],
            "interest_level": session["interest_level"],
            "key_points": session["key_points"],
            "call_outcome": session["call_outcome"],
            "total_exchanges": len([t for t in session["live_transcript"] if t["type"] in ["customer_speech", "ai_response"]])
        }
    
    def generate_conversation_summary(self, call_sid: str) -> Optional[str]:
        """Generate a comprehensive conversation summary"""
        if call_sid not in self.active_sessions:
            return None
        
        session = self.active_sessions[call_sid]
        transcript = session["live_transcript"]
        
        if not transcript:
            return "No conversation recorded."
        
        # Generate summary
        summary_parts = []
        summary_parts.append(f"Call Duration: {(datetime.utcnow() - session['start_time']).total_seconds():.0f} seconds")
        summary_parts.append(f"Customer Sentiment: {session['customer_sentiment'].title()}")
        summary_parts.append(f"Interest Level: {session['interest_level'].title()}")
        
        # Add conversation flow
        summary_parts.append("\nConversation Flow:")
        for entry in transcript[-10:]:  # Last 10 exchanges
            speaker = "🤖 Agent" if entry["speaker"] == "AI_Agent" else "👤 Customer"
            summary_parts.append(f"{speaker}: {entry['text']}")
        
        # Add key points
        if session["key_points"]:
            summary_parts.append("\nKey Points:")
            for point in session["key_points"][-5:]:  # Last 5 key points
                summary_parts.append(f"• {point['point']} ({point['sentiment']})")
        
        return "\n".join(summary_parts)
    
    async def end_transcript_session(self, call_sid: str, final_outcome: str = "completed"):
        """End transcript session and save final data"""
        if call_sid not in self.active_sessions:
            return None
        
        session = self.active_sessions[call_sid]
        
        # Update final outcome
        session["call_outcome"] = final_outcome
        
        # Generate final summary
        final_summary = self.generate_conversation_summary(call_sid)
        
        # Save to database
        try:
            db = get_sync_db()
            if db is not None:
                # Save detailed transcript
                transcript_doc = {
                    "call_sid": call_sid,
                    "agent_id": session["agent_id"],
                    "lead_id": session["lead_id"],
                    "start_time": session["start_time"],
                    "end_time": datetime.utcnow(),
                    "duration": (datetime.utcnow() - session["start_time"]).total_seconds(),
                    "live_transcript": session["live_transcript"],
                    "conversation_summary": final_summary,
                    "customer_sentiment": session["customer_sentiment"],
                    "interest_level": session["interest_level"],
                    "key_points": session["key_points"],
                    "call_outcome": final_outcome,
                    "created_at": datetime.utcnow()
                }
                
                db.live_transcripts.insert_one(transcript_doc)
                
                # Update lead with transcript summary
                db.leads.update_one(
                    {"_id": ObjectId(session["lead_id"])},
                    {"$set": {
                        "last_call_transcript": final_summary,
                        "last_call_sentiment": session["customer_sentiment"],
                        "last_call_interest": session["interest_level"],
                        "last_call_outcome": final_outcome,
                        "last_call_date": datetime.utcnow()
                    }}
                )
                
                logger.info(f"Saved live transcript for call {call_sid}")
        
        except Exception as e:
            logger.error(f"Error saving transcript: {e}")
        
        # Cleanup
        try:
            await session["realtime_service"].disconnect()
        except Exception as e:
            logger.error(f"Error disconnecting realtime service: {e}")
        
        # Remove from active sessions
        if call_sid in self.active_sessions:
            del self.active_sessions[call_sid]
        if call_sid in self.transcript_callbacks:
            del self.transcript_callbacks[call_sid]
        
        return {
            "call_sid": call_sid,
            "final_summary": final_summary,
            "outcome": final_outcome,
            "duration": (datetime.utcnow() - session["start_time"]).total_seconds()
        }
    
    def get_all_active_transcripts(self) -> List[Dict[str, Any]]:
        """Get all currently active transcript sessions"""
        active_transcripts = []
        
        for call_sid, session in self.active_sessions.items():
            transcript_info = self.get_live_transcript(call_sid)
            if transcript_info:
                active_transcripts.append(transcript_info)
        
        return active_transcripts

# Global instance
live_transcript_generator = LiveTranscriptGenerator()

async def start_live_transcript(call_sid: str, agent_id: str, lead_id: str, callback: Optional[Callable] = None):
    """
    Start live transcript generation for a call
    
    Args:
        call_sid: Unique call identifier
        agent_id: Agent performing the call
        lead_id: Lead being called
        callback: Optional callback for real-time transcript updates
    
    Returns:
        Session data if successful, None if failed
    """
    return await live_transcript_generator.start_live_transcript_session(
        call_sid, agent_id, lead_id, callback
    )

def get_live_transcript_data(call_sid: str) -> Optional[Dict[str, Any]]:
    """Get current live transcript data for a call"""
    return live_transcript_generator.get_live_transcript(call_sid)

async def end_live_transcript(call_sid: str, outcome: str = "completed"):
    """End live transcript session and save data"""
    return await live_transcript_generator.end_transcript_session(call_sid, outcome)

def get_all_active_live_transcripts() -> List[Dict[str, Any]]:
    """Get all currently active live transcript sessions"""
    return live_transcript_generator.get_all_active_transcripts()