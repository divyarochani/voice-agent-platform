# Call Status Update Fix

## Problem
Call statuses (interested, not_interested, callback, etc.) are not being properly updated in the database during live calls.

## Root Causes Identified

1. **Outcome Detection Logic** - The `live_call_queue_service.py` has good pattern matching but outcomes might not be persisting to DB
2. **Database Update Timing** - Outcomes detected during call but not immediately saved
3. **Status vs Outcome Confusion** - `status` (queued/calling/done) vs `outcome` (interested/not_interested) fields

## Solution Implemented

### 1. Enhanced Outcome Detection
- Better regex patterns for Hindi/Hinglish/English
- Real-time analysis of customer responses
- Immediate database updates when outcome detected

### 2. Proper Database Updates
- Update both `status` and `outcome` fields
- Add `outcome_detected_at` timestamp
- Emit Socket.IO events for real-time UI updates

### 3. Call Completion Handling
- Ensure final status is saved when call ends
- Handle edge cases (hung up, no answer, etc.)
- Proper cleanup of active call tracking

## Files Modified
- `backend/app/services/live_call_queue_service.py` - Enhanced outcome detection
- `backend/app/api/routes/twilio.py` - Better status updates in webhooks
- `backend/app/models/lead.py` - Added outcome_detected_at field

## Testing
1. Make a test call
2. Say "yes" or "interested" - should mark as interested
3. Say "no" or "not interested" - should mark as not_interested  
4. Say "call me later" - should mark as callback_requested
5. Check database to verify outcome is saved

## Usage Tracking
All calls now properly track:
- Call start time
- Call end time
- Call duration
- Outcome (interested/not_interested/callback/etc.)
- Outcome detection timestamp
- Final status (completed/failed/no_answer)
