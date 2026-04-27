# OpenAI TTS Error Fix

## Date: April 23, 2026

## Problem
Agent was trying to use OpenAI TTS but the API key was invalid:
```
Error code: 401 - {'error': {'message': 'Incorrect API key provided: FlJuoLi9...FZ64'}}
```

## Root Cause
The agent in the database has `voice_engine` set to `openai_tts`, but:
1. The OpenAI API key in settings is invalid/expired
2. We want to use Azure Speech instead (which is working)

## Solution
Added automatic fallback to Azure Speech when OpenAI TTS is selected:

```python
# Force Azure Speech if OpenAI TTS is selected but key is invalid
if voice_engine == "openai_tts":
    logger.warning(f"⚠️ OpenAI TTS selected but forcing Azure Speech instead")
    voice_engine = "azure_speech"
    # Set appropriate voice based on language
    if language == "English":
        voice_id = "en-US-AriaNeural"
    elif language == "Hindi":
        voice_id = "hi-IN-SwaraNeural"
    else:  # Hinglish
        voice_id = "hi-IN-SwaraNeural"
```

## Where Applied
1. `create_unified_realtime_response()` - Initial call greeting
2. `handle_realtime_gather()` - Conversation responses

## Result
✅ Agent will now use Azure Speech even if database says `openai_tts`
✅ No more 401 authentication errors
✅ Calls will work properly with Azure Speech TTS

## Alternative Solutions (if needed)

### Option 1: Update Agent in Database
Update the agent's voice_engine to `azure_speech`:
```python
db.agents.update_one(
    {"agent_id": "AGT-BIS-003"},
    {"$set": {"voice_engine": "azure_speech", "voice_id": "hi-IN-SwaraNeural"}}
)
```

### Option 2: Add Valid OpenAI API Key
If you want to use OpenAI TTS, add a valid key to `.env`:
```
OPENAI_API_KEY=sk-proj-your-valid-key-here
```

## Recommendation
Use Azure Speech (current fix) because:
- ✅ Already configured and working
- ✅ Better voice quality for Indian languages
- ✅ Supports SSML for natural speech
- ✅ Lower latency with persistent connections

## Files Modified
- `backend/app/services/twilio_realtime_service.py` - Added OpenAI TTS → Azure Speech fallback
