import json
import logging
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from bson import ObjectId
from app.core.auth import get_current_user
from app.core.database import get_db
from app.services.script_generator import generate_script
from app.services.byom_voice_service import stream_business_script_byom

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/scripts", tags=["scripts"])


class ScriptRequest(BaseModel):
    campaign_name: str
    goal_text:     str
    language:      str = "English"
    tone:          str = "Friendly"


async def _get_biz_info(current_user: dict) -> tuple[str, str]:
    """Resolve business name & type for the logged-in user."""
    db = get_db()
    biz_name = "Your Business"
    biz_type = "Business"
    try:
        if db is not None:
            profile = await db.business_profiles.find_one({"user_id": ObjectId(current_user["_id"])})
            if profile:
                biz_name = profile.get("business_name", biz_name)
                biz_type = profile.get("business_type", biz_type)
            else:
                user_data = await db.users.find_one({"_id": ObjectId(current_user["_id"])})
                if user_data:
                    biz_name = user_data.get("business_name", biz_name)
                    biz_type = user_data.get("business_type", biz_type)
    except Exception as e:
        logger.error(f"Could not fetch business info: {e}")
    return biz_name, biz_type


# ── Standard (non-streaming) endpoint — kept for backward compatibility ────────
@router.post("/generate")
async def gen(data: ScriptRequest, current_user=Depends(get_current_user)):
    biz_name, biz_type = await _get_biz_info(current_user)
    logger.info(f"Generating script for: {biz_name} ({biz_type}), lang={data.language}")
    script = await generate_script(
        biz_name=biz_name,
        biz_type=biz_type,
        campaign=data.campaign_name,
        goal=data.goal_text,
        language=data.language,
        tone=data.tone,
    )
    return {"script": script}


# ── SSE streaming endpoint — frontend gets tokens as they arrive ───────────────
@router.post("/generate/stream")
async def gen_stream(data: ScriptRequest, current_user=Depends(get_current_user)):
    """
    Server-Sent Events endpoint.
    Streams script tokens in real-time so the frontend can display them as they arrive.

    SSE format:
        data: {"token": "Hello"}\\n\\n
        data: {"token": " there"}\\n\\n
        data: [DONE]\\n\\n
    """
    biz_name, biz_type = await _get_biz_info(current_user)
    logger.info(f"[STREAM] Generating script for: {biz_name}, lang={data.language}")

    business_info = {
        "name":     biz_name,
        "type":     biz_type,
        "campaign": data.campaign_name,
        "goal":     data.goal_text,
        "language": data.language,
        "tone":     data.tone,
    }

    async def event_generator():
        try:
            async for token in stream_business_script_byom(business_info, data.language):
                payload = json.dumps({"token": token})
                yield f"data: {payload}\n\n"
        except Exception as e:
            logger.error(f"[STREAM] Error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control":     "no-cache",
            "X-Accel-Buffering": "no",
            "Connection":        "keep-alive",
        },
    )