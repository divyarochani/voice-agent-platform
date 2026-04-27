"""
Cache Cleanup Service - Periodically cleans up expired cache entries
"""
import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Global flag to control cleanup task
_cleanup_task = None
_cleanup_interval = 300  # 5 minutes

async def start_cache_cleanup():
    """Start the background cache cleanup task"""
    global _cleanup_task
    
    if _cleanup_task is not None:
        logger.info("Cache cleanup task already running")
        return
    
    logger.info("Starting cache cleanup task...")
    _cleanup_task = asyncio.create_task(_cleanup_loop())
    logger.info("✅ Cache cleanup task started")

async def stop_cache_cleanup():
    """Stop the background cache cleanup task"""
    global _cleanup_task
    
    if _cleanup_task is not None:
        logger.info("Stopping cache cleanup task...")
        _cleanup_task.cancel()
        try:
            await _cleanup_task
        except asyncio.CancelledError:
            pass
        _cleanup_task = None
        logger.info("✅ Cache cleanup task stopped")

async def _cleanup_loop():
    """Background loop that periodically cleans up caches"""
    while True:
        try:
            await asyncio.sleep(_cleanup_interval)
            await cleanup_all_caches()
        except asyncio.CancelledError:
            logger.info("Cache cleanup loop cancelled")
            break
        except Exception as e:
            logger.error(f"Error in cache cleanup loop: {e}")

async def cleanup_all_caches():
    """Clean up all caches"""
    try:
        from app.services.call_engine import _clean_cache
        _clean_cache(datetime.utcnow().timestamp())
        logger.info("✅ Cleaned call_engine cache")
    except Exception as e:
        logger.error(f"Error cleaning call_engine cache: {e}")
    
    try:
        from app.services.user_initiated_whatsapp_service import user_initiated_whatsapp_service
        user_initiated_whatsapp_service._clean_whatsapp_cache()
        user_initiated_whatsapp_service._clean_welcome_cache()
        user_initiated_whatsapp_service._clean_keyword_cache()
        logger.info("✅ Cleaned WhatsApp service caches")
    except Exception as e:
        logger.error(f"Error cleaning WhatsApp service caches: {e}")
    
    try:
        from app.services.twilio_realtime_service import (
            _clean_audio_cache, 
            _clean_response_cache, 
            cleanup_call_cache,
            _conversation_states
        )
        _clean_audio_cache()
        _clean_response_cache()
        cleanup_call_cache()  # Clean expired call data cache
        
        # Clean orphaned conversation states (older than 1 hour)
        current_time = datetime.utcnow().timestamp()
        orphaned_calls = [
            call_sid for call_sid, state in _conversation_states.items()
            if current_time - state.get("created_at", 0) > 3600  # 1 hour
        ]
        for call_sid in orphaned_calls:
            del _conversation_states[call_sid]
        
        if orphaned_calls:
            logger.info(f"🧹 Cleaned {len(orphaned_calls)} orphaned conversation states")
        
        logger.info("✅ Cleaned realtime service caches (including call data and conversation states)")
    except Exception as e:
        logger.error(f"Error cleaning realtime service caches: {e}")
