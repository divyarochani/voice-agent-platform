"""
Azure Service Bus Service for WhatsApp Event Processing
Receives events from Event Grid and processes them reliably
"""
import asyncio
import json
import logging
from typing import Dict, Any
from azure.servicebus.aio import ServiceBusClient
from azure.servicebus import ServiceBusMessage
from datetime import datetime

from app.core.config import settings
from app.core.database import get_db
from app.services.user_initiated_whatsapp_service import user_initiated_whatsapp_service

logger = logging.getLogger(__name__)


class AzureServiceBusService:
    def __init__(self):
        self.connection_string = getattr(settings, "AZURE_SERVICE_BUS_CONNECTION_STRING", None)
        self.queue_name = getattr(settings, "AZURE_SERVICE_BUS_QUEUE_NAME", "whatsapp-events")
        self.client = None
        
        if self.connection_string:
            logger.info(f"✅ Azure Service Bus configured for queue: {self.queue_name}")
        else:
            logger.warning("⚠️ Azure Service Bus connection string not configured")

    async def start_listener(self):
        """Start listening for messages from Service Bus queue"""
        if not self.connection_string:
            logger.error("❌ Service Bus connection string not configured")
            return

        try:
            self.client = ServiceBusClient.from_connection_string(
                conn_str=self.connection_string,
                logging_enable=True
            )
            
            logger.info(f"🚀 Starting Service Bus listener for queue: {self.queue_name}")
            
            async with self.client:
                receiver = self.client.get_queue_receiver(queue_name=self.queue_name)
                
                async with receiver:
                    while True:
                        try:
                            # Receive messages (wait up to 30 seconds)
                            received_msgs = await receiver.receive_messages(
                                max_message_count=10,
                                max_wait_time=30
                            )
                            
                            for msg in received_msgs:
                                try:
                                    await self._process_message(msg)
                                    await receiver.complete_message(msg)
                                    logger.info(f"✅ Message processed and completed")
                                    
                                except Exception as e:
                                    logger.error(f"❌ Error processing message: {e}")
                                    # Dead letter the message if processing fails
                                    await receiver.dead_letter_message(
                                        msg, 
                                        reason="ProcessingError",
                                        error_description=str(e)
                                    )
                                    
                        except Exception as e:
                            logger.error(f"❌ Error receiving messages: {e}")
                            await asyncio.sleep(5)  # Wait before retrying
                            
        except Exception as e:
            logger.error(f"❌ Service Bus listener error: {e}")

    async def _process_message(self, message):
        """Process a single Service Bus message containing WhatsApp event"""
        try:
            # Parse the message body
            message_body = str(message)
            event_data = json.loads(message_body)
            
            logger.info(f"📨 Processing Service Bus message: {message.message_id}")
            logger.info(f"📋 Event data: {json.dumps(event_data, indent=2)}")
            
            # Handle Event Grid validation events
            if isinstance(event_data, list):
                events = event_data
            else:
                events = [event_data]
            
            # Get database connection - fix the async generator issue
            try:
                db_gen = get_db()
                db = await db_gen.__anext__()
            except Exception as db_error:
                logger.warning(f"⚠️ Database connection failed: {db_error}")
                db = None
            
            for event in events:
                await self._handle_whatsapp_event(event, db)
                
        except json.JSONDecodeError as e:
            logger.error(f"❌ Invalid JSON in Service Bus message: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Error processing Service Bus message: {e}")
            raise

    async def _handle_whatsapp_event(self, event: Dict[str, Any], db):
        """Handle individual WhatsApp event from Service Bus"""
        event_type = event.get("eventType", "")
        logger.info(f"🔄 Processing event type: {event_type}")
        
        # Handle Event Grid subscription validation
        if event_type == "Microsoft.EventGrid.SubscriptionValidationEvent":
            validation_code = event["data"]["validationCode"]
            logger.info(f"📋 Event Grid validation code: {validation_code}")
            # Note: For Service Bus, validation is handled differently
            return
        
        # Handle WhatsApp message received
        elif event_type == "Microsoft.Communication.AdvancedMessageReceived":
            data = event.get("data", {})
            
            user_number = data.get("from", "")
            msg_text = data.get("content", "")  # ACS uses "content" not "message"
            message_id = data.get("messageId") or event.get("id", "")
            channel = data.get("to", "")
            
            logger.info(f"📱 WhatsApp message - From: {user_number} | Content: {msg_text}")
            
            if not user_number or not msg_text:
                logger.warning("⚠️ Missing from/content - skipping event")
                return
            
            phone = self._clean_phone(user_number)
            
            # Check if lead has active conversation window
            lead = await db.leads.find_one({"phone": phone}) if db else None
            
            has_active_window = False
            if lead:
                expires = lead.get("whatsapp_conversation_expires")
                has_active_window = bool(expires and datetime.utcnow() <= expires)
            
            # Route to appropriate handler
            if not has_active_window:
                logger.info(f"🆕 First/new conversation for {phone}")
                result = await user_initiated_whatsapp_service.handle_user_first_message(
                    user_phone=phone,
                    user_message=msg_text,
                    db=db,
                )
            else:
                logger.info(f"💬 Returning conversation for {phone}")
                result = await user_initiated_whatsapp_service.handle_user_reply(
                    user_phone=phone,
                    user_message=msg_text,
                    db=db,
                )
            
            logger.info(f"📤 Reply result: {result}")
        
        # Handle delivery status updates
        elif event_type == "Microsoft.Communication.AdvancedMessageDeliveryStatusUpdated":
            data = event.get("data", {})
            message_id = data.get("messageId")
            status = data.get("status")
            recipient = data.get("recipient", "")
            
            logger.info(f"📊 Delivery status: {message_id} → {status} for {recipient}")
            
            if db and recipient and message_id:
                phone = self._clean_phone(recipient)
                await db.leads.update_one(
                    {"phone": phone},
                    {"$set": {
                        f"azure_whatsapp_status_{message_id}": status,
                        "azure_whatsapp_last_update": datetime.utcnow(),
                    }},
                )
        else:
            logger.info(f"ℹ️ Unhandled event type: {event_type}")

    @staticmethod
    def _clean_phone(raw: str) -> str:
        """Strip whatsapp: prefix and leading + for consistent DB lookups"""
        return str(raw).replace("whatsapp:", "").replace("+", "").strip()

    async def send_test_message_to_queue(self, test_event: Dict[str, Any]):
        """Send a test message to the Service Bus queue for testing"""
        if not self.connection_string:
            logger.error("❌ Service Bus connection string not configured")
            return False
        
        try:
            async with ServiceBusClient.from_connection_string(self.connection_string) as client:
                sender = client.get_queue_sender(queue_name=self.queue_name)
                
                async with sender:
                    message = ServiceBusMessage(json.dumps(test_event))
                    await sender.send_messages(message)
                    logger.info(f"✅ Test message sent to Service Bus queue")
                    return True
                    
        except Exception as e:
            logger.error(f"❌ Error sending test message to Service Bus: {e}")
            return False


# Global singleton
azure_service_bus_service = AzureServiceBusService()