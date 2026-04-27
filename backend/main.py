from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import socketio

from app.core.database import connect_db, disconnect_db
from app.websocket.call_events import sio
from app.api.routes import auth, agents, leads, calls, scripts, business, twilio

# Create FastAPI app
app = FastAPI(title="Kainskep Agent AI API", version="1.0.0", docs_url="/docs")

# Add request logging middleware to debug auth issues
@app.middleware("http")
async def log_requests(request: Request, call_next):
    import logging
    logger = logging.getLogger(__name__)
    
    # Log all incoming requests with auth header status
    auth_header = request.headers.get("authorization", "MISSING")
    logger.info(f"📨 {request.method} {request.url.path} - Auth: {auth_header[:30] if auth_header != 'MISSING' else 'MISSING'}...")
    
    response = await call_next(request)
    
    # Log response status
    if response.status_code >= 400:
        logger.warning(f"❌ {request.method} {request.url.path} - Status: {response.status_code}")
    
    return response

# Add validation error handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "body": "Invalid request data"}
    )

# CORS - More permissive configuration for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Add static file serving for audio files
from fastapi.staticfiles import StaticFiles
import os

# Create static directory if it doesn't exist
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Mount Socket.io - This wraps the FastAPI app with Socket.IO
socket_app = socketio.ASGIApp(sio, other_asgi_app=app)

# Startup / shutdown events must be on the FastAPI app, not socket_app

# Startup / shutdown
@app.on_event("startup")
async def startup():
    await connect_db()
    import asyncio
    from app.services.cache_cleanup import start_cache_cleanup
    asyncio.create_task(start_cache_cleanup())
    # TTS pre-warming disabled temporarily to investigate issues
    # from app.services.azure_speech_service import prewarm_tts_cache
    # asyncio.create_task(prewarm_tts_cache())

@app.on_event("shutdown")
async def shutdown():
    await disconnect_db()
    # Stop background cache cleanup task
    import asyncio
    from app.services.cache_cleanup import stop_cache_cleanup
    await stop_cache_cleanup()

# Register routes
app.include_router(auth.router)
app.include_router(agents.router)
app.include_router(leads.router)
app.include_router(calls.router)
app.include_router(scripts.router)
app.include_router(business.router)
app.include_router(twilio.router)

# Add WhatsApp, SMS, Email, and Survey routers
from app.api.routes import whatsapp, sms, email, whatsapp_webhook, live_transcripts, business_questionnaire, live_calls, scraping, survey, survey_form, voice_preview  # , live_speech
app.include_router(whatsapp.router)
app.include_router(sms.router)
app.include_router(email.router)
app.include_router(whatsapp_webhook.router)
app.include_router(live_transcripts.router)
app.include_router(business_questionnaire.router)
app.include_router(live_calls.router)  # ✅ Add live calls router
app.include_router(scraping.router)  # ✅ Add scraping router
app.include_router(survey.router)  # ✅ Add survey router
app.include_router(survey_form.router)  # ✅ Add public survey form router
app.include_router(voice_preview.router)  # ✅ Add voice preview router
# app.include_router(live_speech.router)  # Disabled - using GPT Realtime Mini instead

@app.get("/api/dashboard")
async def dashboard_stats(db=None):
    from app.core.auth import get_current_user
    from fastapi import Depends
    from app.core.database import get_db
    # This endpoint needs auth — see routes/calls.py for proper version
    return {"message": "Use GET /api/dashboard with auth header"}

@app.get("/health")
async def health(): return {"status": "ok", "service": "Kainskep Agent AI"}

# IMPORTANT: Run with socket_app to enable Socket.IO for live call updates
# Command: uvicorn main:socket_app --reload --port 8000