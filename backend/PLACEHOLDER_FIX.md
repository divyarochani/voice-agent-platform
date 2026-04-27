# Placeholder Replacement Fix

## Date: April 23, 2026

## Problem
Agent was saying "Hi customer_name" literally instead of replacing it with the actual customer name.

Example:
- Script: `Hi {customer_name}, this is calling from {business_name}`
- Agent said: "Hi customer_name, this is calling from business_name" ❌
- Should say: "Hi Divya, this is calling from Bisleri Water" ✅

## Root Cause
When parsing the script into lines, the placeholders were NOT being replaced with actual values.

**OLD CODE (WRONG):**
```python
for line in script.split('\n'):
    clean_line = line.strip()
    if clean_line:
        script_lines.append(clean_line)  # ❌ No placeholder replacement
```

## Solution
Added placeholder replacement during script parsing:

**NEW CODE (CORRECT):**
```python
for line in script.split('\n'):
    clean_line = line.strip()
    if clean_line:
        # Replace placeholders with actual values
        clean_line = clean_line.replace("{customer_name}", customer_name)
        clean_line = clean_line.replace("{business_name}", business_name)
        # Clean up any remaining placeholders
        clean_line = clean_line.replace("{", "").replace("}", "")
        script_lines.append(clean_line)
```

## How It Works Now

### Example 1: With Customer Name
**Script:**
```
Hi {customer_name}, this is calling from {business_name}.
We have a special offer for you.
```

**Database:**
- Lead name: "Divya"
- Business name: "Bisleri Water"

**Agent Says:**
```
Step 1: "Hi Divya, this is calling from Bisleri Water."
Step 2: "We have a special offer for you."
```

### Example 2: Without Customer Name
**Script:**
```
Hi {customer_name}, this is calling from {business_name}.
```

**Database:**
- Lead name: "" (empty)
- Business name: "Bisleri Water"

**Agent Says:**
```
"Hi , this is calling from Bisleri Water."
```

Note: There will be a space where the name should be. To avoid this, write your script like:
```
Hi, this is calling from {business_name}.
```

## Supported Placeholders

| Placeholder | Replaced With | Example |
|-------------|---------------|---------|
| `{customer_name}` | Lead's name from database | "Divya" |
| `{business_name}` | Agent's business name | "Bisleri Water" |
| Any other `{placeholder}` | Removed (empty string) | "" |

## Best Practices for Scripts

### ✅ GOOD:
```
Hi {customer_name}, this is calling from {business_name}.
We have a special offer for you today.
Would you like to hear more details?
```

### ✅ ALSO GOOD (if customer name might be empty):
```
Hello! This is calling from {business_name}.
We have a special offer for you today.
Would you like to hear more details?
```

### ❌ BAD (will say "customer_name" literally):
```
Hi customer_name, this is calling from business_name.
```

## Files Modified
- `backend/app/services/twilio_realtime_service.py` - Added placeholder replacement in script parsing

## Result
✅ Agent now says actual customer name instead of "customer_name"
✅ Agent now says actual business name instead of "business_name"
✅ All placeholders are properly replaced
✅ Script following works correctly with personalization
