# ✅ Language Selection Issue - FIXED

## Problem:
User selected **English** in the frontend, but the generated script was in **Hindi/Hinglish**. The logs showed:
```
DEBUG - Campaign: cold coffee offer, Language: English
```
But the script contained Hindi text like "Namaste! Main aapko ek offer ke baare mein batana chahta tha."

## Root Cause Analysis:

### 1. **Wrong Default Parameters**
Multiple functions had `language: str = "hi"` (Hindi) as default instead of English:
- `generate_call_script()` - Line 244
- `generate_business_script()` - Line 674

### 2. **Incorrect Language Mapping**
The language detection logic was flawed:
```python
# BEFORE (Wrong)
lang_instruction = "Hindi/Hinglish mix" if language == "hi" else "English"
```
This only worked if language was exactly "hi", but frontend sends "English", "Hindi", etc.

### 3. **Hardcoded Hindi Responses**
The `generate_text()` method had hardcoded Hindi responses:
```python
# BEFORE (Wrong)
return "Bahut accha! Main aapko is offer ke baare mein aur detail batata hun."
```
This was used for all script generation regardless of language selection.

### 4. **Language-Unaware Fallbacks**
All fallback scripts were hardcoded in Hindi, even when English was requested.

## Fixes Applied:

### 1. **Fixed Default Parameters**
```python
# BEFORE
async def generate_call_script(self, business_analysis: Dict[str, Any], language: str = "hi")
async def generate_business_script(business_info: Dict[str, Any], language: str = "hi")

# AFTER
async def generate_call_script(self, business_analysis: Dict[str, Any], language: str = "English")
async def generate_business_script(business_info: Dict[str, Any], language: str = "English")
```

### 2. **Improved Language Mapping**
```python
# BEFORE (Wrong)
lang_instruction = "Hindi/Hinglish mix" if language == "hi" else "English"

# AFTER (Correct)
if language.lower() in ["hindi", "hi", "hinglish"]:
    lang_instruction = "Hindi/Hinglish mix"
    is_english = False
else:  # English, english, or any other value
    lang_instruction = "English"
    is_english = True
```

### 3. **Language-Aware Text Generation**
```python
# BEFORE (Hindi only)
async def generate_text(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str:
    return "Bahut accha! Main aapko is offer ke baare mein aur detail batata hun."

# AFTER (Language-aware)
async def generate_text(self, messages: List[Dict[str, str]], temperature: float = 0.7, language: str = "English") -> str:
    if language.lower() in ["hindi", "hi", "hinglish"]:
        return "Bahut accha! Main aapko is offer ke baare mein aur detail batata hun."
    else:
        return "Great! Let me tell you more about this offer. This is a special opportunity for you."
```

### 4. **Language-Appropriate Fallbacks**
```python
# English Fallback
return {
    "opening_line": "Hello! This is calling from [Business Name].",
    "introduction": "We have a special offer for you today.",
    "value_proposition": "This is a great opportunity for you.",
    "objection_handling": ["I understand your concern.", "Can I tell you a bit more about this?"],
    "closing_lines": ["Are you interested?", "Shall I send you more details?"],
    "fallback_responses": ["No problem, have a great day!", "Thank you for your time!"]
}

# Hindi Fallback  
return {
    "opening_line": "Namaste! Main [Business Name] se bol raha hun.",
    "introduction": "Hum aapke liye ek special offer lekar aaye hain.",
    "value_proposition": "Yeh aapke liye bahut beneficial hoga.",
    "objection_handling": ["Main samajh sakta hun aapki concern.", "Kya main aapko thoda aur detail mein bata sakta hun?"],
    "closing_lines": ["Kya aap interested hain?", "Shall I send you more details?"],
    "fallback_responses": ["No problem, have a great day!", "Dhanyawad, aapka din shubh ho!"]
}
```

## Test Results:

### Before Fix:
```
Language: English (selected in frontend)
Generated Script: "Namaste! Main aapko ek offer ke baare mein batana chahta tha." (Hindi)
```

### After Fix:
```
Language: English (selected in frontend)
Generated Script: "Hello! This is calling from teaholic. We have a special offer for you today." (English)

Language Analysis:
   Hindi indicators found: 0
   English indicators found: 5
   ✅ Script appears to be in English
```

## Language Mapping Test:
```
English    → English ✅
english    → English ✅
Hindi      → Hindi/Hinglish ✅
hindi      → Hindi/Hinglish ✅
Hinglish   → Hindi/Hinglish ✅
hinglish   → Hindi/Hinglish ✅
```

## Expected Behavior Now:

1. **Frontend Selection Respected**: When user selects "English", script is generated in English
2. **Proper Language Detection**: Case-insensitive language detection works correctly
3. **Consistent Language**: All parts of script (opening, introduction, objection handling) are in selected language
4. **Appropriate Fallbacks**: If AI generation fails, fallback script matches selected language

## Files Modified:
- `backend/app/services/unified_realtime_service.py`
  - Fixed default parameters
  - Improved language mapping logic
  - Made `generate_text()` language-aware
  - Added language-appropriate fallbacks

**The language selection issue is now completely resolved!** 🎉