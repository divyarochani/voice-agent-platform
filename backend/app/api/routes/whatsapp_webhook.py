"""
WhatsApp webhook — Azure Event Grid only, no Twilio.
Routes incoming ACS AdvancedMessageReceived events to the correct handler.
"""
from fastapi import APIRouter, Request, Depends
from app.core.database import get_db
from app.services.user_initiated_whatsapp_service import user_initiated_whatsapp_service
from datetime import datetime
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


# ── helpers ──────────────────────────────────────────────────────────────────

def _clean_phone(raw: str) -> str:
    """Strip whatsapp: prefix and leading + so DB lookups are consistent."""
    return str(raw).replace("whatsapp:", "").replace("+", "").strip()


# ── validation (Azure fires a GET + a POST validation event) ─────────────────

@router.get("/whatsapp-incoming")
@router.get("/azure-whatsapp")
async def validate_webhook_get(request: Request):
    """Azure Event Grid manual handshake via GET."""
    code = request.query_params.get("validationCode")
    if code:
        logger.info(f"GET validation: {code}")
        return {"validationResponse": code}
    return {"status": "ok"}


# ── main incoming webhook ─────────────────────────────────────────────────────

@router.post("/whatsapp-incoming")
@router.post("/azure-whatsapp")
async def handle_whatsapp_incoming(request: Request, db=Depends(get_db)):
    """
    Handles all Azure Event Grid events for the WhatsApp channel.
    Supports both /whatsapp-incoming and /azure-whatsapp endpoints so either
    URL in the Event Grid subscription works.
    """
    logger.info(f"📨 Webhook hit: {request.url.path}")

    try:
        events = await request.json()

        if not isinstance(events, list):
            events = [events]

        logger.info(f"Received {len(events)} event(s)")

        # ── Azure Event Grid subscription validation (POST) ───────────────
        first = events[0] if events else {}
        if first.get("eventType") == "Microsoft.EventGrid.SubscriptionValidationEvent":
            code = first["data"]["validationCode"]
            logger.info(f"POST validation: {code}")
            return {"validationResponse": code}

        # ── process each event ────────────────────────────────────────────
        for event in events:
            event_type = event.get("eventType", "")
            logger.info(f"Processing: {event_type}")

            if event_type == "Microsoft.Communication.AdvancedMessageReceived":
                data = event.get("data", {})

                # BUG FIX: ACS sends "content", not "message"
                user_number  = data.get("from", "")
                msg_text     = data.get("content", "")   # ← correct field
                message_id   = data.get("messageId") or event.get("id", "")
                channel      = data.get("to", "")

                logger.info(f"From: {user_number} | Content: {msg_text} | Channel: {channel}")

                if not user_number or not msg_text:
                    logger.warning("Missing from/content — skipping event")
                    continue

                phone = _clean_phone(user_number)

                # ── BUG FIX: route first-time vs returning users correctly ──
                # Check if this lead has an active conversation window already
                lead = await db.leads.find_one({"phone": phone}) if db else None

                has_active_window = False
                if lead:
                    expires = lead.get("whatsapp_conversation_expires")
                    has_active_window = bool(expires and datetime.utcnow() <= expires)

                if not has_active_window:
                    # First message OR window expired → open a new conversation
                    logger.info(f"First/new conversation for {phone}")
                    result = await user_initiated_whatsapp_service.handle_user_first_message(
                        user_phone=phone,
                        user_message=msg_text,
                        db=db,
                    )
                else:
                    # Returning user within the 24-hr window
                    logger.info(f"Returning conversation for {phone}")
                    result = await user_initiated_whatsapp_service.handle_user_reply(
                        user_phone=phone,
                        user_message=msg_text,
                        db=db,
                    )

                logger.info(f"Reply result: {result}")

            elif event_type == "Microsoft.Communication.AdvancedMessageDeliveryStatusUpdated":
                data       = event.get("data", {})
                message_id = data.get("messageId")
                status     = data.get("status")
                recipient  = data.get("recipient", "")

                logger.info(f"Delivery status: {message_id} → {status} for {recipient}")

                if db and recipient and message_id:
                    phone = _clean_phone(recipient)
                    await db.leads.update_one(
                        {"phone": phone},
                        {"$set": {
                            f"azure_whatsapp_status_{message_id}": status,
                            "azure_whatsapp_last_update": datetime.utcnow(),
                        }},
                    )
            else:
                logger.info(f"Unhandled event type: {event_type}")

        return {"status": "ok"}

    except Exception as e:
        logger.exception(f"Error in whatsapp webhook: {e}")
        return {"status": "error", "message": str(e)}


# ── debug endpoint (keep for troubleshooting) ─────────────────────────────────

@router.post("/whatsapp-debug")
async def debug_whatsapp_webhook(request: Request):
    raw = await request.body()
    logger.info(f"DEBUG RAW: {raw.decode()}")
    try:
        json_data = await request.json()
        logger.info(f"DEBUG JSON: {json_data}")
    except Exception:
        pass
    return {"status": "ok", "body_length": len(raw), "headers": dict(request.headers)}