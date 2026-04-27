import socketio
from app.core.database import get_sync_db
import logging

logger = logging.getLogger(__name__)

sio = socketio.AsyncServer(
    async_mode="asgi", 
    cors_allowed_origins="*",
    logger=False,  # Disable verbose Socket.IO logs
    engineio_logger=False  # Disable Engine.IO logs
)

@sio.event
async def connect(sid, environ):
    logger.info(f"✅ Client connected: {sid}")
    print(f"✅ Client connected: {sid}")

@sio.event
async def disconnect(sid):
    logger.info(f"❌ Client disconnected: {sid}")
    print(f"❌ Client disconnected: {sid}")

@sio.event
async def join_agent(sid, data):
    """Client joins an agent's room to receive live updates."""
    agent_id = data.get("agent_id")
    if agent_id:
        await sio.enter_room(sid, f"agent_{agent_id}")
        logger.info(f"📡 Client {sid} joined room: agent_{agent_id}")
        print(f"📡 Client {sid} joined room: agent_{agent_id}")

async def emit_call_update(agent_id: str, event: str, data: dict):
    """Emit event to all clients watching this agent."""
    await sio.emit(event, data, room=f"agent_{agent_id}")

async def emit_transcript(agent_id: str, lead_name: str, speaker: str, text: str):
    await emit_call_update(agent_id, "transcript_update", {
        "lead_name": lead_name, "speaker": speaker, "text": text
    })

async def emit_call_started(agent_id: str, lead: dict):
    await emit_call_update(agent_id, "call_started", lead)

async def emit_call_ended(agent_id: str, outcome: str, stats: dict):
    await emit_call_update(agent_id, "call_ended", {"outcome": outcome, "stats": stats})
