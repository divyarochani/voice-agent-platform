# AI Line Selection Fix - No More "I understand your concern"

## Date: April 23, 2026

## Problems Fixed

### Problem 1: Agent Repeating Same Line
Agent was saying "Hi Divya, how are you today?" twice and not listening to customer response.

**Root Cause:** AI was not successfully selecting a line number, falling back to line 1 repeatedly.

### Problem 2: Agent Saying "I understand your concern"
Agent was saying generic responses like "I understand your concern" instead of script lines.

**Root Cause:** Old fallback code was calling `generate_script_based_response()` which generated generic responses.

## Solutions Applied

### Fix 1: Improved AI Prompt (Simpler & More Direct)

**OLD PROMPT (Too Complex):**
```
You are a sales agent. You must respond using ONLY lines from the script below.

AVAILABLE SCRIPT LINES (choose one):
[lines]

CONVERSATION SO FAR:
[history]

CUSTOMER JUST SAID: "..."

INSTRUCTIONS:
1. Pick the MOST APPROPRIATE line number...
2. Consider what the customer said...
[7 more instructions]

Which line number should you use? Reply with ONLY the number:
```

**NEW PROMPT (Simple & Direct):**
```
Pick the best line number to respond to the customer.

SCRIPT LINES:
[lines]

CUSTOMER SAID: "..."

Rules:
- If this is the first response, pick line 1
- If customer asks a question, pick the line that answers it
- If customer says yes/okay/interested, pick the next line in sequence
- If customer says no/not interested, pick the last line

Reply with ONLY the line number (just the digit):
```

### Fix 2: Better Number Extraction

**OLD (Weak):**
```python
for word in line_selection.split():
    if word.strip().isdigit():
        line_number = int(word.strip())
        break
```

**NEW (Robust):**
```python
import re

# Method 1: Find first digit using regex
numbers = re.findall(r'\d+', line_selection)
if numbers:
    line_number = int(numbers[0])

# Method 2: Check if entire response is a number
if not line_number and line_selection.strip().isdigit():
    line_number = int(line_selection.strip())
```

### Fix 3: Removed "I understand" Fallback

**REMOVED THIS CODE:**
```python
# Check if we got fallback response
if "I understand" in ai_response and "How can I help" in ai_response:
    logger.warning("⚠️ Got fallback from BYOM, using script-based response")
    ai_response = generate_script_based_response(...)  # ❌ REMOVED
```

**NOW:** Agent ONLY uses script lines, never generates generic responses.

### Fix 4: Better Exception Handling

**OLD (Used generic responses):**
```python
except Exception as e:
    ai_response = generate_script_based_response(...)  # ❌ Generic
```

**NEW (Uses sequential script line):**
```python
except Exception as e:
    # Use next sequential line from script
    line_index = min(conversation_step - 1, len(script_lines) - 1)
    ai_response = script_lines[line_index]  # ✅ From script
```

### Fix 5: Enhanced Logging

Added detailed logging to debug AI selection:
```python
logger.info(f"🤖 AI selecting best script line...")
logger.info(f"🤖 Customer said: {speech_result}")
logger.info(f"🤖 Conversation step: {conversation_step}")
logger.info(f"🤖 AI raw response: '{line_selection}'")
logger.info(f"🤖 Extracted line number: {line_number}")
```

### Fix 6: Lower Temperature & Longer Timeout

```python
# OLD
temperature=0.3, max_tokens=10, timeout=1.0

# NEW
temperature=0.1,  # More deterministic
max_tokens=5,     # Just need a number
timeout=1.5       # More time to respond
```

## How It Works Now

### Example Call Flow:

**Script:**
```
1. Hi Divya, this is from Bisleri Water.
2. We have a 20% discount on bulk orders.
3. This offer is valid only this week.
4. Would you like to place an order?
```

**Conversation:**
```
Agent: "Hi Divya, this is from Bisleri Water." (Line 1)
Customer: "Hi, what's the offer?"

🤖 AI selecting best script line...
🤖 Customer said: Hi, what's the offer?
🤖 Conversation step: 2
🤖 AI raw response: '2'
🤖 Extracted line number: 2
✅ AI selected line 2/4: We have a 20% discount on bulk orders.

Agent: "We have a 20% discount on bulk orders." (Line 2)
Customer: "How long is this valid?"

🤖 AI selecting best script line...
🤖 Customer said: How long is this valid?
🤖 AI raw response: '3'
🤖 Extracted line number: 3
✅ AI selected line 3/4: This offer is valid only this week.

Agent: "This offer is valid only this week." (Line 3)
```

## What's Fixed

✅ Agent no longer repeats the same line
✅ Agent listens to customer responses
✅ Agent selects appropriate script line based on what customer says
✅ No more "I understand your concern" generic responses
✅ Agent ONLY uses exact lines from your script
✅ Better logging for debugging
✅ More reliable line number extraction

## Files Modified
- `backend/app/services/twilio_realtime_service.py` - Improved AI selection and removed fallbacks

## Testing
Check the logs for these messages:
```
🤖 AI selecting best script line...
🤖 Customer said: [what customer said]
🤖 AI raw response: '[AI response]'
🤖 Extracted line number: [number]
✅ AI selected line [X]/[total]: [script line]
```

If you see:
- `⚠️ AI selection invalid` - AI returned invalid number, using sequential
- `⚠️ AI timeout` - AI took too long, using sequential
- `❌ AI selection error` - Exception occurred, using sequential

All fallbacks now use sequential script lines, never generic responses!
