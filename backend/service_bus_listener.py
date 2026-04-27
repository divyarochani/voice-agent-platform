#!/usr/bin/env python3
"""
Azure Service Bus Listener for WhatsApp Events
Run this as a separate process to listen for WhatsApp events from Service Bus
"""
import asyncio
import logging
import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.azure_service_bus_service import azure_service_bus_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('service_bus_listener.log')
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Main function to start the Service Bus listener"""
    logger.info("🚀 Starting Azure Service Bus WhatsApp Event Listener...")
    
    try:
        # Start the Service Bus listener
        await azure_service_bus_service.start_listener()
        
    except KeyboardInterrupt:
        logger.info("👋 Service Bus listener stopped by user")
    except Exception as e:
        logger.error(f"❌ Service Bus listener error: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())