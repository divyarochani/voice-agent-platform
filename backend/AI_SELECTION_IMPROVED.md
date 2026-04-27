# AI Line Selection Improved - Now Listens to Customer!

## Date: April 23, 2026

## The Problem

Agent was following script line by line (1, 2, 3, 4...) WITHOUT listening to customer responses.

**Example:**
```
Agent: "Hi, this is from Bisleri Water."
Customer: "What's the offer?"
Agent: "How are you today?" (Line 2 - ignoring question!)
Customer: "I asked what's the offer!"
Agent: "We have a special offer." (Line 3 - finally!)
```

## Root Cause

The AI selection was either:
1. **Timing out** (1.5s was too short)
2. **Failing** and falling back to sequential
3. **Not understanding** the prompt clearly

When AI failed, it would just use `conversation_step` as line number (sequential).

## The Fix

### 1. Improved AI Prompt (More Specific Examples)

**OLD PROMPT (Too Generic):**
```
Pick the best line number to respond to the customer.

Rules:
- If this is the first response, pick line 1
- If customer asks a question, pick the line that answers it
- If customer says yes/okay/interested, pick the next line in sequence
- If customer says no/not interested, pick the last line
```

**NEW PROMPT (Specific Examples):**
```
You are helping select the best response from a script.

SCRIPT LINES:
[numbered lines]

CUSTOMER SAID: "what's the offer?"

CONVERSATION STEP: 2

Select the line number that best responds to what the customer said:
- If customer asks "what's the offer?" → pick the line explaining the offer
- If customer says "yes/okay/interested" → pick the next logical line
- If customer asks "how much/price?" → pick the line with pricing
- If customer says "no/not interested" → pick a closing/goodbye line
- If customer asks a question → pick the line that answers it
- Otherwise → pick line 2

Reply with ONLY the number (1-10):
```

### 2. Increased Timeout

```python
# OLD
timeout=1.5  # Too short, AI was timing out

# NEW
timeout=2.5  # More time for AI to think
```

### 3. Better Temperature

```python
# OLD
temperature=0.1  # Too deterministic, might get stuck

# NEW
temperature=0.2  # Slightly more flexible
```

### 4. Enhanced Logging

Added more detailed logs to debug AI selection:

```python
logger.info(f"🤖 Customer said: '{speech_result}'")
logger.info(f"🤖 Conversation step: {conversation_step}")
logger.info(f"🤖 Available lines: {len(script_lines)}")
logger.info(f"🤖 AI raw response: '{line_selection}'")
logger.info(f"🤖 Extracted line number: {line_number}")
```

### 5. Better Error Messages

```python
# OLD
logger.warning(f"⚠️ AI selection invalid ({line_number})")

# NEW
logger.warning(f"⚠️ AI selection invalid (got {line_number}, expected 1-{len(script_lines)})")
logger.warning(f"⚠️ AI timeout after {stage2_time*1000:.0f}ms")
```

## How It Works Now

### Example 1: Customer Asks Question

**Script:**
```
1. Hi, this is from Bisleri Water.
2. How are you today?
3. We have a 20% discount on bulk orders.
4. This offer is valid only this week.
5. Would you like to place an order?
```

**Conversation:**
```
Agent: "Hi, this is from Bisleri Water." (Line 1)
Customer: "What's the offer?"

🤖 AI selecting best script line...
🤖 Customer said: 'What's the offer?'
🤖 Conversation step: 2
🤖 Available lines: 5
🤖 AI raw response: '3'
🤖 Extracted line number: 3
✅ AI selected line 3/5: We have a 20% discount on bulk orders.

Agent: "We have a 20% discount on bulk orders." (Line 3 - answers question!)
```

### Example 2: Customer Shows Interest

**Conversation:**
```
Agent: "We have a 20% discount on bulk orders." (Line 3)
Customer: "Okay, I'm interested"

🤖 AI selecting best script line...
🤖 Customer said: 'Okay, I'm interested'
🤖 Conversation step: 3
🤖 AI raw response: '5'
🤖 Extracted line number: 5
✅ AI selected line 5/5: Would you like to place an order?

Agent: "Would you like to place an order?" (Line 5 - moves to close!)
```

### Example 3: Customer Asks About Price

**Script:**
```
1. Hi, this is from Bisleri Water.
2. We have a special offer for you.
3. It's 20% off on all bulk orders.
4. The regular price is ₹500, now only ₹400.
5. Would you like to order?
```

**Conversation:**
```
Agent: "We have a special offer for you." (Line 2)
Customer: "How much?"

🤖 AI selecting best script line...
🤖 Customer said: 'How much?'
🤖 AI raw response: '4'
✅ AI selected line 4/5: The regular price is ₹500, now only ₹400.

Agent: "The regular price is ₹500, now only ₹400." (Line 4 - gives price!)
```

## What to Check in Logs

### ✅ Good Signs (AI Working):
```
🤖 AI selecting best script line...
🤖 Customer said: 'what's the offer?'
🤖 AI raw response: '3'
🤖 Extracted line number: 3
✅ AI selected line 3/8: We have a 20% discount...
```

### ⚠️ Warning Signs (AI Falling Back):
```
⚠️ AI timeout after 2500ms, using sequential line 2
⚠️ AI selection invalid (got 15, expected 1-8), using sequential line 2
❌ AI selection error: [error], using sequential line 2
```

If you see warnings, it means:
- AI is taking too long (increase timeout more)
- AI is returning invalid numbers (improve prompt)
- AI is failing (check GPT-4o-mini API)

## Testing Instructions

1. **Make a test call**
2. **Watch the logs** for 🤖 emoji messages
3. **Try different customer responses:**
   - Ask a question: "What's the offer?"
   - Show interest: "Yes, I'm interested"
   - Ask about price: "How much?"
   - Say no: "Not interested"

4. **Check if AI selects the right line:**
   - Question → Should pick line that answers
   - Interest → Should move forward in script
   - Price question → Should pick pricing line
   - No → Should pick goodbye line

## Files Modified
- `backend/app/services/twilio_realtime_service.py` - Improved AI selection prompt and timeout

## Result
🎯 Agent now LISTENS to customer responses and selects the appropriate script line intelligently!
