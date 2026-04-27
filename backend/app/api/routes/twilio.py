from fastapi import APIRouter, Request, Form
from fastapi.responses import Response
from twilio.twiml.voice_response import VoiceResponse, Gather, Say
from twilio.twiml.messaging_response import MessagingResponse
from app.core.database import get_sync_db
from app.services.call_engine import get_ai_response, detect_outcome
from app.services.tts_service import text_to_speech
from app.core.config import settings
import asyncio
import logging
from bson import ObjectId
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/twilio", tags=["twilio"])

@router.post("/voice")
async def voice_webhook(request: Request, agent_id: str = "", lead_id: str = ""):
    """Main voice webhook when call starts - FIXED VERSION."""
    print(f"DEBUG - Voice webhook called: agent_id={agent_id}, lead_id={lead_id}")
    
    try:
        # Get form data to check for any Twilio parameters
        form_data = await request.form()
        call_sid = form_data.get("CallSid", "unknown")
        from_number = form_data.get("From", "")
        to_number = form_data.get("To", "")
        
        print(f"DEBUG - Call details: SID={call_sid}, From={from_number}, To={to_number}")
        
        db = get_sync_db()
        
        # Development mode - handle None database
        if db is None:
            print("DEBUG - Development mode detected")
            resp = VoiceResponse()
            resp.say("Development mode - Twilio webhooks not available", voice="Polly.Aditi", language="hi-IN")
            resp.hangup()
            return Response(content=str(resp), media_type="application/xml")
        
        # Get agent data with error handling
        agent = None
        if agent_id:
            try:
                agent = db.agents.find_one({"agent_id": agent_id})
                print(f"DEBUG - Found agent: {agent.get('campaign_name', 'Unknown') if agent else 'None'}")
            except Exception as e:
                print(f"DEBUG - Error finding agent: {e}")
        
        # Use safe defaults if agent not found
        if agent:
            script = agent.get("script", "")
            language = agent.get("language", "Hindi")
            campaign_name = agent.get("campaign_name", "our course")
        else:
            script = ""
            language = "Hindi"
            campaign_name = "our course"
        
        print(f"DEBUG - Using language: {language}")
        
        # Map language to Twilio settings with safe defaults
        if language == "English":
            twilio_language = "en-US"
            twilio_voice = "Polly.Joanna"
        else:  # Hindi or Hinglish - use Hindi settings
            twilio_language = "hi-IN"
            twilio_voice = "Polly.Aditi"
        
        # Extract and clean first line from script
        intro_line = ""
        if script:
            lines = script.split("\n")
            for line in lines:
                clean_line = line.strip()
                if clean_line and not clean_line.startswith("//") and not clean_line.startswith("#"):
                    intro_line = clean_line
                    break
        
        # Use fallback if no intro found
        if not intro_line:
            if script:
                # If we have a script but no clean intro, use a generic one
                intro_line = "Namaste! Aap se baat karna chahta tha."
            else:
                # If no script at all, this means agent setup is incomplete
                intro_line = "Namaste! Technical issue hai. Main baad mein call karunga."
        
        # Limit intro length to prevent TwiML issues
        if len(intro_line) > 200:
            intro_line = intro_line[:200] + "..."
        
        print(f"DEBUG - Using intro: {intro_line[:50]}...")
        
        # Get agent's voice settings
        # Always use Azure Speech — voice_id is the one user selected in UI
        voice_engine = "azure_speech"
        voice_id = agent.get("voice_id", None)
        
        print(f"DEBUG - Agent voice settings: engine={voice_engine}, voice_id={voice_id}")
        
        # Try to use agent's selected voice engine
        try:
            print(f"DEBUG - Attempting to use {voice_engine} TTS...")
            
            # Build gather URL with proper encoding - USE NEW REALTIME ENDPOINT
            # CRITICAL FIX: Must include call_sid for conversation state tracking
            gather_url = f"/api/twilio/realtime-gather"
            if agent_id and lead_id:
                gather_url += f"?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}"
            
            print(f"DEBUG - Gather URL: {gather_url}")
            
            # Use agent's selected voice engine and voice_id
            audio_data = await text_to_speech(
                text=intro_line,
                engine=voice_engine,
                voice_id=voice_id,
                language=language
            )
            
            if audio_data and len(audio_data) > 1000:  # Valid audio data
                # Save audio to static directory
                import tempfile
                import os
                
                # Create static directory path
                static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../static")
                static_dir = os.path.abspath(static_dir)
                
                # Ensure static directory exists
                os.makedirs(static_dir, exist_ok=True)
                
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                temp_file.write(audio_data)
                temp_file.close()
                
                # Create public URL for Twilio
                audio_filename = os.path.basename(temp_file.name)
                audio_url = f"{settings.APP_URL}/static/{audio_filename}"
                
                print(f"DEBUG - Generated {voice_engine} audio: {audio_url}")
                
                # Create TwiML with selected voice audio
                resp = VoiceResponse()
                
                gather = Gather(
                    input="speech", 
                    timeout=10,
                    speech_timeout="auto",
                    action=gather_url,
                    method="POST", 
                    language=twilio_language
                )
                
                # Play selected voice audio instead of Twilio TTS
                gather.play(audio_url)
                resp.append(gather)
                
                # Fallback with same voice engine
                fallback_audio = await text_to_speech(
                    text="Koi jawab nahi mila. Hum baad mein dobara call karenge.",
                    engine=voice_engine,
                    voice_id=voice_id,
                    language=language
                )
                
                if fallback_audio:
                    fallback_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                    fallback_temp.write(fallback_audio)
                    fallback_temp.close()
                    fallback_url = f"{settings.APP_URL}/static/{os.path.basename(fallback_temp.name)}"
                    resp.play(fallback_url)
                else:
                    resp.say("Dhanyawad!", voice=twilio_voice, language=twilio_language)
                
                print(f"DEBUG - Using {voice_engine} TTS successfully")
                
            else:
                print(f"DEBUG - {voice_engine} failed, using Twilio TTS fallback")
                raise Exception(f"{voice_engine} returned invalid audio")
                
        except Exception as e:
            print(f"DEBUG - {voice_engine} error: {e}, falling back to Twilio TTS")
            
            # Fallback to Twilio TTS
            resp = VoiceResponse()
            
            gather = Gather(
                input="speech", 
                timeout=10,
                speech_timeout="auto",
                action=gather_url,
                method="POST", 
                language=twilio_language
            )
            
            # Add the intro message to gather
            gather.say(intro_line, voice=twilio_voice, language=twilio_language)
            resp.append(gather)
            
            # Add fallback message if no response
            fallback_msg = "Koi jawab nahi mila. Hum baad mein dobara call karenge. Dhanyawad!"
            resp.say(fallback_msg, voice=twilio_voice, language=twilio_language)
        
        # Generate final TwiML
        twiml_content = str(resp)
        print(f"DEBUG - Generated TwiML length: {len(twiml_content)}")
        print(f"DEBUG - TwiML preview: {twiml_content[:200]}...")
        
        return Response(content=twiml_content, media_type="application/xml")
        
    except Exception as e:
        print(f"ERROR - Voice webhook failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Return a minimal safe fallback response
        try:
            resp = VoiceResponse()
            resp.say("Technical problem hai. Hum baad mein call karenge.", voice="Polly.Aditi", language="hi-IN")
            resp.hangup()
            return Response(content=str(resp), media_type="application/xml")
        except Exception as fallback_error:
            print(f"ERROR - Even fallback failed: {fallback_error}")
            # Return absolute minimal response
            return Response(
                content='<?xml version="1.0" encoding="UTF-8"?><Response><Say voice="Polly.Aditi" language="hi-IN">Error occurred</Say><Hangup/></Response>', 
                media_type="application/xml"
            )

@router.post("/voice-realtime")
async def voice_realtime_webhook(request: Request, agent_id: str = "", lead_id: str = ""):
    """Enhanced realtime voice webhook using Unified GPT Realtime Mini Service."""
    print(f"🔥🔥🔥 VOICE WEBHOOK CALLED: agent_id={agent_id}, lead_id={lead_id}")
    
    # Log to file for debugging
    try:
        from datetime import datetime
        import json
        
        form_data = await request.form()
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "endpoint": "voice-realtime",
            "agent_id": agent_id,
            "lead_id": lead_id,
            "form_data": dict(form_data),
            "headers": dict(request.headers)
        }
        
        with open("webhook_calls.log", "a", encoding="utf-8") as f:
            f.write(f"{json.dumps(log_data)}\n")
    except Exception as e:
        print(f"Logging failed: {e}")
    
    try:
        # Get call SID from Twilio
        form_data = await request.form()
        call_sid = form_data.get("CallSid", f"call_{agent_id}_{lead_id}")
        
        print(f"🔥 DEBUG - Call SID: {call_sid}")
        print(f"🔥 DEBUG - Form data: {dict(form_data)}")
        
        # Use the unified realtime service for voice response
        from app.services.twilio_realtime_service import create_unified_realtime_response
        
        twiml_response = await create_unified_realtime_response(agent_id, lead_id, call_sid)
        
        print(f"🔥 DEBUG - Generated TwiML response using Unified GPT Realtime Mini")
        print(f"🔥 DEBUG - TwiML length: {len(twiml_response)}")
        print(f"🔥 DEBUG - TwiML content: {twiml_response[:500]}...")
        
        return Response(content=twiml_response, media_type="application/xml")
        
    except Exception as e:
        print(f"🔥 ERROR - Realtime voice webhook failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback response
        resp = VoiceResponse()
        resp.say("Namaste! Technical issue ho raha hai. Please try again later.", 
                voice="Polly.Aditi", language="hi-IN")
        
        return Response(content=str(resp), media_type="application/xml") 
@router.post("/realtime-gather")
async def realtime_gather_webhook(request: Request, agent_id: str = "", lead_id: str = "", call_sid: str = "",
                                SpeechResult: str = Form(""), Confidence: str = Form("0")):
    """Enhanced gather webhook using Unified GPT Realtime Mini Service."""
    print(f"🎉🎉🎉 SPEECH DETECTED! GATHER WEBHOOK CALLED!")
    print(f"🎉 call_sid={call_sid}, agent_id={agent_id}, lead_id={lead_id}")
    print(f"🎉 Speech: '{SpeechResult}', Confidence: {Confidence}")
    
    # Log to file for debugging
    try:
        from datetime import datetime
        import json
        
        form_data = await request.form()
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "endpoint": "realtime-gather",
            "agent_id": agent_id,
            "lead_id": lead_id,
            "call_sid": call_sid,
            "speech_result": SpeechResult,
            "confidence": Confidence,
            "form_data": dict(form_data)
        }
        
        with open("webhook_calls.log", "a", encoding="utf-8") as f:
            f.write(f"{json.dumps(log_data)}\n")
    except Exception as e:
        print(f"Logging failed: {e}")
    
    try:
        # Use the unified realtime service for handling the gather
        from app.services.twilio_realtime_service import handle_realtime_gather
        
        print(f"🎉 DEBUG - Calling handle_realtime_gather with speech: '{SpeechResult}'")
        twiml_response = await handle_realtime_gather(agent_id, lead_id, call_sid, SpeechResult)
        print(f"🎉 DEBUG - handle_realtime_gather returned: {len(twiml_response) if twiml_response else 0} characters")
        
        print(f"🎉 DEBUG - Generated TwiML response using Unified GPT Realtime Mini")
        return Response(content=twiml_response, media_type="application/xml")
        
    except Exception as e:
        print(f"🔥 ERROR - Realtime gather webhook failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback response
        resp = VoiceResponse()
        resp.say("Sorry, there was a technical issue. Please try again later.", 
                voice="Polly.Aditi", language="hi-IN")
        
        return Response(content=str(resp), media_type="application/xml")
        
        print(f"DEBUG - AI response: {ai_response}")
        
        # Detect outcome
        outcome = "no_answer"
        try:
            if processed_speech.strip():
                from app.services.call_engine import detect_outcome
                outcome = detect_outcome(processed_speech)
        except Exception as e:
            print(f"DEBUG - Outcome detection failed: {e}")
        
        print(f"DEBUG - Detected outcome: {outcome}")

        # Save transcript data
        try:
            if db is not None and agent_id and lead_id and processed_speech.strip():
                db.call_logs.insert_one({
                    "lead_id": lead_id,
                    "agent_id": agent_id,
                    "call_sid": call_sid,
                    "user_id": agent.get("user_id", "") if 'agent' in locals() else "",
                    "call_type": "realtime_voice_call",
                    "direction": "outbound",
                    "status": "in_progress",
                    "customer_speech": processed_speech,
                    "speech_confidence": float(Confidence) if Confidence else 0.0,
                    "ai_response": ai_response,
                    "detected_outcome": outcome,
                    "language": language,
                    "azure_speech_used": True,  # Mark that we're using Azure Speech
                    "created_at": datetime.utcnow()
                })
                print(f"DEBUG - Transcript saved with Azure Speech flag")
        except Exception as e:
            print(f"DEBUG - Failed to save transcript: {e}")

        # Create TwiML response with agent's selected TTS engine (FIX: no longer hardcoded)
        # Always use Azure Speech — voice_id from agent DB (what user selected in UI)
        _voice_engine = "azure_speech"
        _voice_id = agent.get("voice_id", None) if 'agent' in locals() and agent else None

        try:
            print(f"DEBUG - Attempting to use {_voice_engine} TTS for AI response...")

            audio_data = await text_to_speech(
                text=ai_response,
                engine=_voice_engine,
                voice_id=_voice_id,
                language=language
            )
            
            if audio_data and len(audio_data) > 1000:  # Valid audio data
                # Save audio to static directory
                import tempfile
                import os
                
                # Create static directory path
                static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../static")
                static_dir = os.path.abspath(static_dir)
                
                # Ensure static directory exists
                os.makedirs(static_dir, exist_ok=True)
                
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                temp_file.write(audio_data)
                temp_file.close()
                
                # Create public URL for Twilio
                audio_filename = os.path.basename(temp_file.name)
                audio_url = f"{settings.APP_URL}/static/{audio_filename}"
                
                print(f"DEBUG - Generated Azure Speech TTS audio: {audio_url}")
                
                # Create TwiML response based on outcome
                resp = VoiceResponse()
                
                if outcome == "not_interested":
                    # End call politely if not interested
                    resp.play(audio_url)
                    
                    # Generate goodbye message with agent's selected voice engine
                    goodbye_audio = await text_to_speech(
                        text="Dhanyawad aapka time dene ke liye. Have a good day!",
                        engine=_voice_engine,
                        voice_id=_voice_id,
                        language=language
                    )
                    
                    if goodbye_audio:
                        goodbye_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                        goodbye_temp.write(goodbye_audio)
                        goodbye_temp.close()
                        goodbye_url = f"{settings.APP_URL}/static/{os.path.basename(goodbye_temp.name)}"
                        resp.play(goodbye_url)
                    else:
                        resp.say("Dhanyawad!", voice=twilio_voice, language=twilio_language)
                    
                    resp.hangup()
                    
                    # Mark lead as done
                    if db is not None and lead_id:
                        try:
                            db.leads.update_one({"_id": ObjectId(lead_id)},
                                {"$set": {"outcome": outcome, "status": "done", "called_at": datetime.utcnow()}})
                        except Exception as e:
                            print(f"DEBUG - Failed to update lead: {e}")
                
                elif outcome == "interested":
                    # Continue conversation for interested leads
                    gather = Gather(
                        input="speech", 
                        timeout=12, 
                        speech_timeout="auto",
                        action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
                        method="POST", 
                        language=twilio_language,
                        enhanced=True,
                        speech_model="experimental_conversations"
                    )
                    gather.play(audio_url)
                    resp.append(gather)
                    
                    # Add fallback if no response
                    resp.say("Kya aap sun rahe hain? Main wait kar rahi hun.", voice=twilio_voice, language=twilio_language)
                    resp.hangup()
                
                else:
                    # Continue conversation for unclear responses
                    gather = Gather(
                        input="speech", 
                        timeout=10, 
                        speech_timeout="auto",
                        action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
                        method="POST", 
                        language=twilio_language,
                        enhanced=True
                    )
                    gather.play(audio_url)
                    resp.append(gather)
                    
                    # Add fallback if no response
                    resp.say("Samjha. Hum baad mein call karenge.", voice=twilio_voice, language=twilio_language)
                    resp.hangup()
                
                print("DEBUG - Using Azure Speech TTS successfully for realtime gather")
                return Response(content=str(resp), media_type="application/xml")
                
            else:
                print("DEBUG - Azure Speech TTS failed, using Twilio TTS fallback")
                raise Exception("Azure Speech returned invalid audio")
                
        except Exception as e:
            print(f"DEBUG - Azure Speech TTS error: {e}, falling back to Twilio TTS")
            
            # Fallback to Twilio TTS
            resp = VoiceResponse()
            
            if outcome == "not_interested":
                resp.say(ai_response, voice=twilio_voice, language=twilio_language)
                resp.say("Dhanyawad aapka time dene ke liye!", voice=twilio_voice, language=twilio_language)
                resp.hangup()
            elif outcome == "interested":
                gather = Gather(
                    input="speech", 
                    timeout=12, 
                    speech_timeout="auto",
                    action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
                    method="POST", 
                    language=twilio_language
                )
                gather.say(ai_response, voice=twilio_voice, language=twilio_language)
                resp.append(gather)
                resp.say("Kya aap sun rahe hain?", voice=twilio_voice, language=twilio_language)
                resp.hangup()
            else:
                gather = Gather(
                    input="speech", 
                    timeout=10, 
                    speech_timeout="auto",
                    action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
                    method="POST", 
                    language=twilio_language
                )
                gather.say(ai_response, voice=twilio_voice, language=twilio_language)
                resp.append(gather)
                resp.say("Hum baad mein call karenge.", voice=twilio_voice, language=twilio_language)
                resp.hangup()
            
            return Response(content=str(resp), media_type="application/xml")
        
    except Exception as e:
        print(f"ERROR - Realtime gather webhook failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Return a safe fallback response
        resp = VoiceResponse()
        resp.say("Technical problem hai. Call end kar rahe hain.", voice="Polly.Aditi", language="hi-IN")
        resp.hangup()
        return Response(content=str(resp), media_type="application/xml")
        
        # Manually add customer speech to transcript (since we're getting it from Twilio STT)
        if SpeechResult:
            session["live_transcript"].append({
                "timestamp": datetime.utcnow(),
                "speaker": "Customer",
                "text": SpeechResult,
                "type": "customer_speech",
                "confidence": float(Confidence) if Confidence else 0.0
            })
            
            # Analyze customer response
            live_transcript_generator._analyze_customer_response(call_sid, SpeechResult)
        
        # Get agent data
        agent = db.agents.find_one({"agent_id": agent_id}) or {}
        script = agent.get("script", "")
        language = agent.get("language", "English")
        
        # Map language to Twilio settings
        if language == "English":
            twilio_language = "en-US"
            twilio_voice = "Polly.Joanna"
        elif language == "Hindi":
            twilio_language = "hi-IN"
            twilio_voice = "Polly.Aditi"
        else:  # Hinglish
            twilio_language = "hi-IN"
            twilio_voice = "Polly.Aditi"
        
        # Generate AI response using Realtime API context
        # For now, use the existing AI response system but enhanced with transcript context
        from app.services.call_engine import get_ai_response, detect_outcome
        
        # Get conversation history from live transcript
        conversation_history = []
        for entry in session["live_transcript"][-6:]:  # Last 6 exchanges
            if entry["type"] == "customer_speech":
                conversation_history.append(f"Customer: {entry['text']}")
            elif entry["type"] == "ai_response":
                conversation_history.append(f"Agent: {entry['text']}")
        
        # Enhanced context for AI response
        enhanced_context = f"""
        Live Transcript Context:
        - Customer Sentiment: {session['customer_sentiment']}
        - Interest Level: {session['interest_level']}
        - Conversation History: {' | '.join(conversation_history[-3:])}
        
        Current Customer Input: {SpeechResult}
        """
        
        ai_response = await get_ai_response(
            script=script + "\n\n" + enhanced_context, 
            conversation_history=conversation_history, 
            user_input=SpeechResult, 
            language=language
        )
        
        # Limit AI response length for phone calls
        if len(ai_response) > 200:
            ai_response = ai_response[:200] + "..."
        
        print(f"DEBUG - Enhanced AI response: {ai_response}")
        
        # Add AI response to live transcript
        session["live_transcript"].append({
            "timestamp": datetime.utcnow(),
            "speaker": "AI_Agent",
            "text": ai_response,
            "type": "ai_response"
        })
        
        # Detect outcome with enhanced context
        outcome = detect_outcome(SpeechResult)
        session["call_outcome"] = outcome
        
        print(f"DEBUG - Detected outcome: {outcome}")
        
        # Update lead outcome in database immediately
        if outcome and outcome != "no_answer" and lead_id:
            try:
                from bson import ObjectId
                update_result = await db.leads.update_one(
                    {"_id": ObjectId(lead_id)},
                    {"$set": {
                        "outcome": outcome,
                        "outcome_detected_at": datetime.utcnow(),
                        "status": "done" if outcome in ["interested", "not_interested"] else "calling"
                    }}
                )
                print(f"✅ Lead outcome updated: {outcome} (matched: {update_result.matched_count}, modified: {update_result.modified_count})")
            except Exception as e:
                print(f"❌ Failed to update lead outcome: {e}")
        
        # Save enhanced transcript data to call_logs
        try:
            # Get current transcript summary
            transcript_summary = live_transcript_generator.generate_conversation_summary(call_sid)
            
            db.call_logs.insert_one({
                "lead_id": lead_id,
                "agent_id": agent_id,
                "call_sid": call_sid,
                "user_id": agent.get("user_id", ""),
                "call_type": "realtime_voice_call",
                "direction": "outbound",
                "status": "in_progress",
                "customer_speech": SpeechResult,
                "speech_confidence": float(Confidence) if Confidence else 0.0,
                "ai_response": ai_response,
                "detected_outcome": outcome,
                "customer_sentiment": session["customer_sentiment"],
                "interest_level": session["interest_level"],
                "conversation_summary": transcript_summary,
                "language": language,
                "created_at": datetime.utcnow()
            })
            print(f"DEBUG - Enhanced transcript saved to call_logs")
        except Exception as e:
            print(f"DEBUG - Failed to save enhanced transcript: {e}")
        
        # Create TwiML response based on outcome and transcript context
        resp = VoiceResponse()
        
        if outcome == "not_interested":
            # End call politely if not interested
            resp.say(ai_response, voice=twilio_voice, language=twilio_language)
            resp.say("Dhanyawad aapka time dene ke liye. Live transcript saved hai.", voice=twilio_voice, language=twilio_language)
            resp.hangup()
            
            # End transcript session
            await live_transcript_generator.end_transcript_session(call_sid, "not_interested")
            
            # Mark lead as done
            if lead_id:
                db.leads.update_one({"_id": ObjectId(lead_id)},
                    {"$set": {"outcome": outcome, "status": "done", "called_at": datetime.utcnow()}})
        
        elif outcome == "interested":
            # Continue conversation for interested leads
            gather = Gather(
                input="speech", 
                timeout=12, 
                speech_timeout="auto",
                action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
                method="POST", 
                language=twilio_language,
                enhanced=True,
                speech_model="experimental_conversations"
            )
            gather.say(ai_response, voice=twilio_voice, language=twilio_language)
            resp.append(gather)
            
            # Add fallback if no response
            resp.say("Kya aap sun rahe hain? Main wait kar rahi hun.", voice=twilio_voice, language=twilio_language)
            resp.hangup()
        
        else:
            # Continue conversation for unclear responses
            gather = Gather(
                input="speech", 
                timeout=10, 
                speech_timeout="auto",
                action=f"/api/twilio/realtime-gather?agent_id={agent_id}&lead_id={lead_id}&call_sid={call_sid}",
                method="POST", 
                language=twilio_language,
                enhanced=True
            )
            gather.say(ai_response, voice=twilio_voice, language=twilio_language)
            resp.append(gather)
            
            # Add fallback if no response
            resp.say("Live transcript session complete. Hum baad mein call karenge.", voice=twilio_voice, language=twilio_language)
            resp.hangup()
        
        twiml_content = str(resp)
        print(f"DEBUG - Generated enhanced TwiML: {twiml_content[:300]}...")
        
        return Response(content=twiml_content, media_type="application/xml")
        
    except Exception as e:
        print(f"ERROR - Realtime gather webhook failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # End transcript session on error
        try:
            from app.services.live_transcript_service import live_transcript_generator
            await live_transcript_generator.end_transcript_session(call_sid, "error")
        except:
            pass
        
        # Return a safe fallback response
        resp = VoiceResponse()
        resp.say("Realtime processing mein problem hai. Call end kar rahe hain.", voice="Polly.Aditi", language="hi-IN")
        resp.hangup()
        return Response(content=str(resp), media_type="application/xml")

@router.post("/monitor")
async def webhook_monitor(request: Request):
    """Monitor webhook calls for debugging."""
    print("🔍 WEBHOOK MONITOR - Call received")
    
    try:
        # Log request details
        print(f"📍 URL: {request.url}")
        print(f"📍 Method: {request.method}")
        print(f"📍 Headers: {dict(request.headers)}")
        
        # Get form data
        form_data = await request.form()
        print(f"📍 Form Data: {dict(form_data)}")
        
        # Get query parameters
        query_params = dict(request.query_params)
        print(f"📍 Query Params: {query_params}")
        
        # Return simple response
        resp = VoiceResponse()
        resp.say("Monitor webhook received. Debugging successful.", voice="Polly.Aditi", language="hi-IN")
        resp.hangup()
        
        return Response(content=str(resp), media_type="application/xml")
        
    except Exception as e:
        print(f"❌ Monitor webhook error: {e}")
        return Response(
            content='<?xml version="1.0" encoding="UTF-8"?><Response><Say voice="Polly.Aditi" language="hi-IN">Monitor error</Say><Hangup/></Response>', 
            media_type="application/xml"
        )

@router.post("/test-voice")
async def test_voice_webhook(request: Request):
    """Simple test webhook to debug TwiML issues."""
    print("DEBUG - Test voice webhook called")
    
    try:
        # Get form data for debugging
        form_data = await request.form()
        print(f"DEBUG - Form data: {dict(form_data)}")
        
        # Create minimal TwiML response
        resp = VoiceResponse()
        resp.say("Test webhook working. Namaste!", voice="Polly.Aditi", language="hi-IN")
        resp.hangup()
        
        twiml_content = str(resp)
        print(f"DEBUG - Test TwiML: {twiml_content}")
        
        return Response(content=twiml_content, media_type="application/xml")
        
    except Exception as e:
        print(f"ERROR - Test webhook failed: {str(e)}")
        return Response(
            content='<?xml version="1.0" encoding="UTF-8"?><Response><Say voice="Polly.Aditi" language="hi-IN">Test failed</Say><Hangup/></Response>', 
            media_type="application/xml"
        )

@router.post("/fallback")
async def fallback_webhook(request: Request):
    """Fallback webhook when primary handler fails."""
    print("DEBUG - Fallback webhook called")
    
    resp = VoiceResponse()
    resp.say("Kshama kariye, technical problem hai. Hum baad mein call karenge.", voice="Polly.Aditi", language="hi-IN")
    resp.hangup()
    return Response(content=str(resp), media_type="application/xml")

@router.post("/gather")
async def gather_webhook(request: Request, agent_id: str = "", lead_id: str = "",
                         SpeechResult: str = Form(""), Confidence: str = Form("0")):
    """Handle speech input from the lead - FIXED VERSION."""
    print(f"DEBUG - Gather webhook: agent_id={agent_id}, lead_id={lead_id}")
    print(f"DEBUG - Speech: '{SpeechResult}', Confidence: {Confidence}")
    
    try:
        # Get additional form data for debugging
        form_data = await request.form()
        call_sid = form_data.get("CallSid", "unknown")
        print(f"DEBUG - Call SID: {call_sid}")
        
        db = get_sync_db()
        
        # Development mode - handle None database
        if db is None:
            print("DEBUG - Development mode - no database")
            resp = VoiceResponse()
            resp.say("Development mode mein speech processing available nahi hai. Dhanyawad!", voice="Polly.Aditi", language="hi-IN")
            resp.hangup()
            return Response(content=str(resp), media_type="application/xml")
        
        # Get agent data with error handling
        agent = None
        if agent_id:
            try:
                agent = db.agents.find_one({"agent_id": agent_id})
                print(f"DEBUG - Agent found: {bool(agent)}")
            except Exception as e:
                print(f"DEBUG - Error finding agent: {e}")
        
        # Use safe defaults
        if agent:
            script = agent.get("script", "")
            language = agent.get("language", "Hindi")
            voice_engine = agent.get("voice_engine", "azure_speech")
            voice_id = agent.get("voice_id", None)
        else:
            script = ""
            language = "Hindi"
            voice_engine = "azure_speech"
            voice_id = None

        # Always use Azure Speech
        
        # Map language to Twilio settings
        if language == "English":
            twilio_language = "en-US"
            twilio_voice = "Polly.Joanna"
        else:  # Hindi or Hinglish
            twilio_language = "hi-IN"
            twilio_voice = "Polly.Aditi"
        
        print(f"DEBUG - Using language: {language}, voice: {twilio_voice}")

        # Get AI response with error handling
        ai_response = ""
        try:
            if SpeechResult.strip():
                ai_response = await get_ai_response(
                    script=script, 
                    conversation_history=[], 
                    user_input=SpeechResult, 
                    language=language
                )
            else:
                # No speech detected
                ai_response = "Kya aap sun rahe hain? Kripaya jawab dijiye." if language == "Hindi" else "Can you hear me? Please respond."
        except Exception as e:
            print(f"DEBUG - AI response failed: {e}")
            # Use simple fallback
            ai_response = "Samjha. Kya aap interested hain?" if language == "Hindi" else "I understand. Are you interested?"
        
        # Limit AI response length for phone calls
        if len(ai_response) > 150:
            ai_response = ai_response[:150] + "..."
        
        print(f"DEBUG - AI response: {ai_response}")
        
        # Detect outcome with error handling
        outcome = "no_answer"
        try:
            if SpeechResult.strip():
                outcome = detect_outcome(SpeechResult)
        except Exception as e:
            print(f"DEBUG - Outcome detection failed: {e}")
        
        print(f"DEBUG - Detected outcome: {outcome}")

        # Update lead outcome in database immediately
        if outcome and outcome != "no_answer" and lead_id:
            try:
                from bson import ObjectId
                update_result = await db.leads.update_one(
                    {"_id": ObjectId(lead_id)},
                    {"$set": {
                        "outcome": outcome,
                        "outcome_detected_at": datetime.utcnow(),
                        "status": "done" if outcome in ["interested", "not_interested"] else "calling"
                    }}
                )
                print(f"✅ Lead outcome updated: {outcome} (matched: {update_result.matched_count}, modified: {update_result.modified_count})")
            except Exception as e:
                print(f"❌ Failed to update lead outcome: {e}")

        # Save transcript data with error handling
        try:
            if agent and lead_id and SpeechResult.strip():
                # Process transcript for real-time outcome analysis
                from app.services.live_call_queue_service import live_call_queue_service
                
                # Find call in live queue
                call_id = None
                for cid, call_info in live_call_queue_service.active_calls.items():
                    if call_info.get("twilio_call_sid") == call_sid:
                        call_id = cid
                        break
                
                # Process transcript chunk for real-time analysis
                if call_id:
                    await live_call_queue_service.process_transcript_chunk(
                        call_id=call_id,
                        transcript=SpeechResult,
                        speaker="user"
                    )
                
                db.call_logs.insert_one({
                    "lead_id": lead_id,
                    "agent_id": agent_id,
                    "call_sid": call_sid,
                    "user_id": agent.get("user_id", ""),
                    "call_type": "voice_call",
                    "direction": "outbound",
                    "status": "in_progress",
                    "customer_speech": SpeechResult,
                    "speech_confidence": float(Confidence) if Confidence else 0.0,
                    "ai_response": ai_response,
                    "detected_outcome": outcome,
                    "language": language,
                    "azure_speech_used": True,  # Mark that we're using Azure Speech
                    "created_at": datetime.utcnow()
                })
                print(f"DEBUG - Transcript saved successfully with real-time analysis")
        except Exception as e:
            print(f"DEBUG - Failed to save transcript: {e}")

        # Create TwiML response with agent's selected TTS engine (FIX: no longer hardcoded)
        try:
            print(f"DEBUG - Attempting to use {voice_engine} TTS for regular gather...")
            
            audio_data = await text_to_speech(
                text=ai_response,
                engine=voice_engine,
                voice_id=voice_id,
                language=language
            )
            
            if audio_data and len(audio_data) > 1000:  # Valid audio data
                # Save audio to static directory
                import tempfile
                import os
                
                # Create static directory path
                static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../static")
                static_dir = os.path.abspath(static_dir)
                
                # Ensure static directory exists
                os.makedirs(static_dir, exist_ok=True)
                
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                temp_file.write(audio_data)
                temp_file.close()
                
                # Create public URL for Twilio
                audio_filename = os.path.basename(temp_file.name)
                audio_url = f"{settings.APP_URL}/static/{audio_filename}"
                
                print(f"DEBUG - Generated Azure Speech TTS audio: {audio_url}")
                
                # Create TwiML response based on outcome
                resp = VoiceResponse()
                
                if outcome == "not_interested":
                    # End call politely if not interested
                    resp.play(audio_url)
                    
                    # Generate goodbye message with agent's selected voice engine
                    goodbye_audio = await text_to_speech(
                        text="Dhanyawad aapka time dene ke liye. Have a good day!",
                        engine=voice_engine,
                        voice_id=voice_id,
                        language=language
                    )
                    
                    if goodbye_audio:
                        goodbye_temp = tempfile.NamedTemporaryFile(delete=False, suffix='.wav', dir=static_dir)
                        goodbye_temp.write(goodbye_audio)
                        goodbye_temp.close()
                        goodbye_url = f"{settings.APP_URL}/static/{os.path.basename(goodbye_temp.name)}"
                        resp.play(goodbye_url)
                    else:
                        resp.say("Dhanyawad!", voice=twilio_voice, language=twilio_language)
                    
                    resp.hangup()
                    
                    # Mark lead as done
                    try:
                        if lead_id:
                            db.leads.update_one(
                                {"_id": ObjectId(lead_id)},
                                {"$set": {
                                    "outcome": outcome, 
                                    "status": "done", 
                                    "called_at": datetime.utcnow(),
                                    "call_sid": call_sid
                                }}
                            )
                            print(f"DEBUG - Lead marked as not interested")
                    except Exception as e:
                        print(f"DEBUG - Failed to update lead: {e}")
                
                elif outcome == "interested":
                    # Continue conversation for interested leads
                    gather = Gather(
                        input="speech", 
                        timeout=12, 
                        speech_timeout="auto",
                        action=f"/api/twilio/gather?agent_id={agent_id}&lead_id={lead_id}",
                        method="POST", 
                        language=twilio_language
                    )
                    gather.play(audio_url)
                    resp.append(gather)
                    
                    # Add fallback if no response
                    resp.say("Kya aap sun rahe hain? Main wait kar rahi hun.", voice=twilio_voice, language=twilio_language)
                    resp.hangup()
                
                else:
                    # Continue conversation for unclear responses
                    gather = Gather(
                        input="speech", 
                        timeout=10, 
                        speech_timeout="auto",
                        action=f"/api/twilio/gather?agent_id={agent_id}&lead_id={lead_id}",
                        method="POST", 
                        language=twilio_language
                    )
                    gather.play(audio_url)
                    resp.append(gather)
                    
                    # Add fallback if no response
                    resp.say("Lagta hai connection problem hai. Hum baad mein call karenge. Dhanyawad!", voice=twilio_voice, language=twilio_language)
                    resp.hangup()
                
                print("DEBUG - Using Azure Speech TTS successfully for regular gather")
                
            else:
                print("DEBUG - Azure Speech TTS failed, using Twilio TTS fallback")
                raise Exception("Azure Speech returned invalid audio")
                
        except Exception as e:
            print(f"DEBUG - Azure Speech TTS error: {e}, falling back to Twilio TTS")
            
            # Fallback to Twilio TTS
            resp = VoiceResponse()
            
            if outcome == "not_interested":
                # End call politely if not interested
                resp.say(ai_response, voice=twilio_voice, language=twilio_language)
                resp.say("Dhanyawad aapka time dene ke liye. Have a good day!", voice=twilio_voice, language=twilio_language)
                resp.hangup()
                
                # Mark as done with error handling
                try:
                    if lead_id:
                        db.leads.update_one(
                            {"_id": ObjectId(lead_id)},
                            {"$set": {
                                "outcome": outcome, 
                                "status": "done", 
                                "called_at": datetime.utcnow(),
                                "call_sid": call_sid
                            }}
                        )
                        print(f"DEBUG - Lead marked as not interested")
                except Exception as e:
                    print(f"DEBUG - Failed to update lead: {e}")
            
            elif outcome == "interested":
                # Continue conversation for interested leads
                gather = Gather(
                    input="speech", 
                    timeout=12, 
                    speech_timeout="auto",
                    action=f"/api/twilio/gather?agent_id={agent_id}&lead_id={lead_id}",
                    method="POST", 
                    language=twilio_language
                )
                gather.say(ai_response, voice=twilio_voice, language=twilio_language)
                resp.append(gather)
                
                # Add fallback if no response
                resp.say("Kya aap sun rahe hain? Main wait kar rahi hun.", voice=twilio_voice, language=twilio_language)
                resp.hangup()
            
            else:
                # Continue conversation for unclear responses (no_answer, callback, etc.)
                gather = Gather(
                    input="speech", 
                    timeout=10, 
                    speech_timeout="auto",
                    action=f"/api/twilio/gather?agent_id={agent_id}&lead_id={lead_id}",
                    method="POST", 
                    language=twilio_language
                )
                gather.say(ai_response, voice=twilio_voice, language=twilio_language)
                resp.append(gather)
                
                # Add fallback if no response
                resp.say("Lagta hai connection problem hai. Hum baad mein call karenge. Dhanyawad!", voice=twilio_voice, language=twilio_language)
                resp.hangup()
        
        if outcome == "not_interested":
            # End call politely if not interested
            resp.say(ai_response, voice=twilio_voice, language=twilio_language)
            resp.say("Dhanyawad aapka time dene ke liye. Have a good day!", voice=twilio_voice, language=twilio_language)
            resp.hangup()
            
            # Mark as done with error handling
            try:
                if lead_id:
                    db.leads.update_one(
                        {"_id": ObjectId(lead_id)},
                        {"$set": {
                            "outcome": outcome, 
                            "status": "done", 
                            "called_at": datetime.utcnow(),
                            "call_sid": call_sid
                        }}
                    )
                    print(f"DEBUG - Lead marked as not interested")
            except Exception as e:
                print(f"DEBUG - Failed to update lead: {e}")
        
        elif outcome == "interested":
            # Continue conversation for interested leads
            gather = Gather(
                input="speech", 
                timeout=12, 
                speech_timeout="auto",
                action=f"/api/twilio/gather?agent_id={agent_id}&lead_id={lead_id}",
                method="POST", 
                language=twilio_language
            )
            gather.say(ai_response, voice=twilio_voice, language=twilio_language)
            resp.append(gather)
            
            # Add fallback if no response
            resp.say("Kya aap sun rahe hain? Main wait kar rahi hun.", voice=twilio_voice, language=twilio_language)
            resp.hangup()
        
        else:
            # Continue conversation for unclear responses (no_answer, callback, etc.)
            gather = Gather(
                input="speech", 
                timeout=10, 
                speech_timeout="auto",
                action=f"/api/twilio/gather?agent_id={agent_id}&lead_id={lead_id}",
                method="POST", 
                language=twilio_language
            )
            gather.say(ai_response, voice=twilio_voice, language=twilio_language)
            resp.append(gather)
            
            # Add fallback if no response
            resp.say("Lagta hai connection problem hai. Hum baad mein call karenge. Dhanyawad!", voice=twilio_voice, language=twilio_language)
            resp.hangup()
        
        twiml_content = str(resp)
        print(f"DEBUG - Generated TwiML length: {len(twiml_content)}")
        print(f"DEBUG - TwiML preview: {twiml_content[:200]}...")
        
        return Response(content=twiml_content, media_type="application/xml")
        
    except Exception as e:
        print(f"ERROR - Gather webhook failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Return a safe fallback response
        try:
            resp = VoiceResponse()
            resp.say("Technical problem hai. Call end kar rahe hain.", voice="Polly.Aditi", language="hi-IN")
            resp.hangup()
            return Response(content=str(resp), media_type="application/xml")
        except Exception as fallback_error:
            print(f"ERROR - Even fallback failed: {fallback_error}")
            return Response(
                content='<?xml version="1.0" encoding="UTF-8"?><Response><Say voice="Polly.Aditi" language="hi-IN">Call end</Say><Hangup/></Response>', 
                media_type="application/xml"
            )

@router.post("/whatsapp_status")
async def whatsapp_status_webhook(request: Request):
    """Handle WhatsApp message status updates from Twilio."""
    form_data = await request.form()
    message_sid = form_data.get("MessageSid", "")
    message_status = form_data.get("MessageStatus", "")
    to_number = form_data.get("To", "")
    from_number = form_data.get("From", "")
    error_code = form_data.get("ErrorCode", "")
    error_message = form_data.get("ErrorMessage", "")
    
    print(f"DEBUG - WhatsApp status update: MessageSid={message_sid}, Status={message_status}")
    print(f"DEBUG - To: {to_number}, From: {from_number}")
    if error_code:
        print(f"DEBUG - Error: {error_code} - {error_message}")
    
    try:
        db = get_sync_db()
        
        # Development mode - handle None database
        if db is None:
            return Response(content="OK - Development mode")
        
        # Update WhatsApp message status in database
        if to_number and message_sid:
            # Extract phone number (remove 'whatsapp:' prefix)
            phone = to_number.replace('whatsapp:', '')
            
            # Find lead by phone number
            lead = db.leads.find_one({"phone": phone}) or db.leads.find_one({"phone": phone.replace("+91", "")})
            
            if lead:
                # Update lead with WhatsApp status
                update_data = {
                    f"whatsapp_status_{message_sid}": message_status,
                    "whatsapp_last_status_update": datetime.utcnow()
                }
                
                # Track delivery status
                if message_status == "delivered":
                    update_data["whatsapp_delivered"] = True
                    update_data["whatsapp_delivered_at"] = datetime.utcnow()
                elif message_status == "read":
                    update_data["whatsapp_read"] = True
                    update_data["whatsapp_read_at"] = datetime.utcnow()
                elif message_status == "failed":
                    update_data["whatsapp_failed"] = True
                    update_data["whatsapp_error"] = error_message
                
                db.leads.update_one({"_id": lead["_id"]}, {"$set": update_data})
                print(f"DEBUG - Updated lead {lead.get('name', 'Unknown')} with WhatsApp status: {message_status}")
            
            # Also log in call_logs collection for tracking
            db.call_logs.insert_one({
                "lead_id": str(lead["_id"]) if lead else "unknown",
                "message_sid": message_sid,
                "message_status": message_status,
                "to_number": to_number,
                "from_number": from_number,
                "error_code": error_code,
                "error_message": error_message,
                "direction": "outbound",
                "channel": "whatsapp",
                "created_at": datetime.utcnow()
            })
        
        return Response(content="OK")
        
    except Exception as e:
        print(f"ERROR - WhatsApp status webhook failed: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Still return OK to prevent Twilio retries
        return Response(content="OK")

@router.post("/status")
async def status_webhook(request: Request):
    """Enhanced call status webhook from Twilio with real-time outcome tracking."""
    form_data = await request.form()
    call_sid = form_data.get("CallSid", "")
    call_status = form_data.get("CallStatus", "")
    call_duration = form_data.get("CallDuration", "0")
    from_number = form_data.get("From", "")
    to_number = form_data.get("To", "")
    
    print(f"📞 Call status update: CallSid={call_sid}, Status={call_status}, Duration={call_duration}")
    
    # Import live call queue service for real-time updates
    from app.services.live_call_queue_service import live_call_queue_service
    
    # Update live call queue with status
    try:
        await live_call_queue_service.update_call_status(
            call_sid=call_sid,
            status=call_status,
            additional_data={
                "duration": int(call_duration) if call_duration.isdigit() else 0,
                "from_number": from_number,
                "to_number": to_number
            }
        )
    except Exception as e:
        print(f"❌ Error updating live call queue: {e}")
    
    # Handle specific call outcomes in real-time
    try:
        # Find call in live queue to get call_id
        call_id = None
        for cid, call_info in live_call_queue_service.active_calls.items():
            if call_info.get("twilio_call_sid") == call_sid:
                call_id = cid
                break
        
        if call_id:
            if call_status == "busy":
                await live_call_queue_service.handle_call_busy_signal(call_id)
            elif call_status == "no-answer":
                await live_call_queue_service.handle_call_hang_up(call_id, int(call_duration) if call_duration.isdigit() else 0)
            elif call_status == "completed":
                # Check if call was very short (likely hung up)
                duration_seconds = int(call_duration) if call_duration.isdigit() else 0
                await live_call_queue_service.handle_call_hang_up(call_id, duration_seconds)
    except Exception as e:
        print(f"❌ Error handling real-time call outcome: {e}")
    
    # Print Llama usage when call completes (if tracking is implemented)
    if call_status == "completed":
        print("🔥 CALL COMPLETED - Llama 3.3 70B")
        # TODO: Add usage tracking for Llama if needed
    
    db = get_sync_db()
    
    # Development mode - handle None database
    if db is None:
        return Response(content="OK - Development mode")
    
    # ✅ BUG FIX 2: Search by TO number (customer), not FROM number (Twilio)
    # In outbound calls: From = Twilio number, To = customer number
    lead = db.leads.find_one({"phone": to_number}) or \
           db.leads.find_one({"phone": to_number.replace("+91", "")}) or \
           db.leads.find_one({"phone": to_number.replace("+", "")})
    
    if not lead:
        # Fallback: try from_number (in case of inbound calls)
        lead = db.leads.find_one({"phone": from_number}) or \
               db.leads.find_one({"phone": from_number.replace("+91", "")})
    
    logger.info(f"📞 Status webhook: {call_status}, To: {to_number}, Lead found: {lead is not None}")
    if lead:
        # Update lead status based on call outcome
        status_mapping = {
            "completed": "done",
            "busy": "no_answer", 
            "no-answer": "no_answer",
            "failed": "failed",
            "canceled": "failed"
        }
        
        new_status = status_mapping.get(call_status, "failed")
        duration_formatted = f"{int(call_duration)//60}m {int(call_duration)%60}s" if call_duration.isdigit() else "0s"
        
        # Get final usage stats (Llama - TODO: implement if needed)
        usage_stats = {}  # Placeholder for Llama usage tracking
        
        update_data = {
            "status": new_status,
            "call_duration": duration_formatted,
            "twilio_call_sid": call_sid,
            "last_called": datetime.utcnow(),
            "final_llama_usage": usage_stats  # Add final usage stats
        }
        
        # ✅ BUG FIX 3: Only mark no_answer if call was very short (< 10 seconds)
        # Don't overwrite outcome if customer actually spoke
        duration_seconds = int(call_duration) if call_duration.isdigit() else 0
        if call_status == "completed" and not lead.get("outcome") and duration_seconds < 10:
            update_data["outcome"] = "no_answer"
            logger.info(f"📞 Short call ({duration_seconds}s), marking as no_answer")
        elif call_status == "completed" and not lead.get("outcome"):
            logger.info(f"📞 Call completed ({duration_seconds}s) but no outcome detected yet")
        
        db.leads.update_one({"_id": lead["_id"]}, {"$set": update_data})
        
        # Also log in call_logs collection
        db.call_logs.insert_one({
            "lead_id": str(lead["_id"]),
            "agent_id": lead.get("agent_id", ""),
            "twilio_call_sid": call_sid,
            "call_status": call_status,
            "call_duration": duration_formatted,
            "from_number": from_number,
            "to_number": to_number,
            "direction": "outbound",
            "final_gpt_usage": usage_stats,  # Add usage tracking
            "created_at": datetime.utcnow()
        })
    
    return Response(content="OK")

@router.post("/test-speech")
async def test_speech_webhook(request: Request):
    """Ultra simple test webhook for speech recognition"""
    print("🧪 DEBUG - Test speech webhook called")
    
    try:
        form_data = await request.form()
        print(f"🧪 DEBUG - Form data: {dict(form_data)}")
        
        # Create the simplest possible TwiML with speech recognition
        resp = VoiceResponse()
        
        # Simple greeting
        resp.say("Hello! This is a speech test. Please say something.", 
                voice="Polly.Aditi", language="hi-IN")
        
        # Ultra simple gather
        gather = resp.gather(
            input="speech",
            timeout=20,
            speech_timeout=3,
            action="/api/twilio/test-speech-result",
            method="POST",
            language="hi-IN"
        )
        
        gather.say("Please speak now.", voice="Polly.Aditi", language="hi-IN")
        resp.append(gather)
        
        # Fallback
        resp.say("No speech detected. Goodbye.", voice="Polly.Aditi", language="hi-IN")
        resp.hangup()
        
        twiml_content = str(resp)
        print(f"🧪 DEBUG - Test TwiML: {twiml_content}")
        
        return Response(content=twiml_content, media_type="application/xml")
        
    except Exception as e:
        print(f"❌ ERROR - Test speech webhook failed: {e}")
        return Response(
            content='<?xml version="1.0" encoding="UTF-8"?><Response><Say voice="Polly.Aditi" language="hi-IN">Test failed</Say><Hangup/></Response>', 
            media_type="application/xml"
        )

@router.post("/test-speech-result")
async def test_speech_result_webhook(request: Request, SpeechResult: str = Form(""), Confidence: str = Form("0")):
    """Handle test speech results"""
    print(f"🎉 SPEECH DETECTED! Result: '{SpeechResult}', Confidence: {Confidence}")
    
    try:
        form_data = await request.form()
        print(f"🧪 DEBUG - Speech result form data: {dict(form_data)}")
        
        resp = VoiceResponse()
        
        if SpeechResult:
            resp.say(f"Great! I heard you say: {SpeechResult}", voice="Polly.Aditi", language="hi-IN")
        else:
            resp.say("I didn't catch that, but the webhook was called!", voice="Polly.Aditi", language="hi-IN")
        
        resp.hangup()
        
        return Response(content=str(resp), media_type="application/xml")
        
    except Exception as e:
        print(f"❌ ERROR - Test speech result failed: {e}")
        resp = VoiceResponse()
        resp.say("Test completed.", voice="Polly.Aditi", language="hi-IN")
        resp.hangup()
        return Response(content=str(resp), media_type="application/xml")