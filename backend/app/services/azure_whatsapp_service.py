"""
Azure Communication Services - WhatsApp only (no Twilio).
send_text_message wraps the synchronous ACS SDK in a thread
so it does not block FastAPI's async event loop.
"""
import asyncio
import logging
from azure.communication.messages import NotificationMessagesClient
from azure.communication.messages.models import TextNotificationContent
from app.core.config import settings

logger = logging.getLogger(__name__)


class AzureWhatsAppService:
    def __init__(self):
        try:
            self.client = NotificationMessagesClient.from_connection_string(
                settings.AZURE_COMMUNICATION_CONNECTION_STRING
            )
            self.channel_id = getattr(settings, "AZURE_WHATSAPP_CHANNEL_ID", None)
            logger.info(f"✅ Azure WhatsApp Service initialized. Channel: {self.channel_id}")
        except Exception as e:
            logger.error(f"❌ Failed to init Azure WhatsApp Service: {e}")
            self.client = None

    def _send_sync(self, to_phone: str, message: str) -> dict:
        """Synchronous ACS call — runs inside a ThreadPoolExecutor."""
        if not to_phone.startswith("+"):
            to_phone = f"+{to_phone}"

        content = TextNotificationContent(
            channel_registration_id=self.channel_id,
            to=[to_phone],
            content=message,
        )
        response = self.client.send(content)

        if response.receipts:
            receipt = response.receipts[0]
            logger.info(f"✅ Sent to {to_phone}: {receipt.message_id}")
            return {"success": True, "message_id": receipt.message_id, "to": str(receipt.to)}
        logger.error(f"❌ No receipts for {to_phone}")
        return {"success": False, "error": "No receipts received", "to": to_phone}

    async def send_text_message(self, to_phone: str, message: str) -> dict:
        """
        Async wrapper. ACS SDK is synchronous so we offload it to a thread
        to avoid blocking FastAPI's event loop.
        """
        if not self.client:
            return {"success": False, "error": "Azure WhatsApp client not initialized"}
        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._send_sync, to_phone, message)
        except Exception as e:
            logger.error(f"❌ send_text_message error for {to_phone}: {e}")
            return {"success": False, "error": str(e), "to": to_phone}


# Global singleton
azure_whatsapp_service = AzureWhatsAppService()