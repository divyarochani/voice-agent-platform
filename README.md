# Kainskep Agent AI - Voice Calling Platform

AI-powered voice calling platform for automated customer outreach with real-time monitoring.

## Quick Start

### Backend Setup

1. **Install Dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

3. **Start Server (IMPORTANT!)**
   
   **Option 1: Use Startup Script (Recommended)**
   ```bash
   # Windows
   start_server.bat
   
   # Linux/Mac
   python start_server.py
   ```
   
   **Option 2: Manual Command**
   ```bash
   uvicorn main:socket_app --reload --port 8000
   ```
   
   ⚠️ **CRITICAL:** Use `main:socket_app` NOT `main:app` for Socket.IO support!

4. **Verify Socket.IO is Working**
   ```bash
   python test_socketio_connection.py
   ```
   
   Should show: ✅ SUCCESS - Socket.IO is working!

### Frontend Setup

1. **Install Dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your backend URL
   ```
   
   For local development:
   ```
   VITE_API_URL=http://localhost:8000
   VITE_WS_URL=http://localhost:8000
   ```

3. **Start Development Server**
   ```bash
   npm run dev
   ```

4. **Open Browser**
   ```
   http://localhost:3000
   ```

## Features

- 🎙️ AI Voice Calling with GPT Realtime API
- 📊 Real-time Call Monitoring
- 📞 Live Call Queue Management
- 🎯 Automatic Outcome Detection
- 📧 Customer Survey System
- 💬 WhatsApp Integration (Azure Communication Services)
- 📱 SMS Notifications
- 📈 Analytics Dashboard

## Architecture

### Backend (FastAPI + Socket.IO)
- FastAPI for REST API
- Socket.IO for real-time updates
- MongoDB for data storage
- Celery for background tasks
- Twilio for voice calls
- Azure Communication Services for WhatsApp

### Frontend (React + TypeScript)
- React 18 with TypeScript
- TanStack Query for data fetching
- Zustand for state management
- Socket.IO client for real-time updates
- Tailwind CSS for styling

## Important Notes

### Socket.IO Configuration

The backend has two ASGI apps:
- `app` - Plain FastAPI (no Socket.IO)
- `socket_app` - FastAPI + Socket.IO (required for live features)

**Always start with `socket_app`:**
```bash
uvicorn main:socket_app --reload --port 8000
```

If you use `main:app`, Socket.IO will NOT work and live features will fail silently!

See [SOCKET_IO_SERVER_SETUP.md](SOCKET_IO_SERVER_SETUP.md) for details.

### Environment Variables

**Backend (.env):**
- MongoDB connection string
- Twilio credentials
- Azure Communication Services credentials
- OpenAI API key
- APP_URL (for webhooks)

**Frontend (.env):**
- VITE_API_URL - Backend API URL
- VITE_WS_URL - WebSocket URL (same as API URL for Socket.IO)

## Development Workflow

1. Start backend with Socket.IO support
2. Start frontend dev server
3. Open browser to http://localhost:3000
4. Create account and complete onboarding
5. Create an agent
6. Upload leads
7. Start calling campaign
8. Monitor live calls in real-time

## Testing

### Test Socket.IO Connection
```bash
cd backend
python test_socketio_connection.py
```

### Test Live Call Registration
```bash
cd backend
python test_live_call_registration.py
```

## Troubleshooting

### Live Calls Not Showing

1. Check if server is running with `socket_app`:
   ```bash
   python test_socketio_connection.py
   ```

2. Check frontend WebSocket connection:
   - Open DevTools → Network → WS tab
   - Should see Socket.IO connection

3. Check Live Calls page:
   - Top right should show "Connected" (green)
   - If "Disconnected" (red), restart backend with correct command

### WebSocket Connection Failed

1. Verify `.env` has correct URL:
   ```
   VITE_WS_URL=http://localhost:8000
   ```
   (Use `http://` or `https://`, NOT `ws://`)

2. Restart frontend dev server after changing `.env`

## Documentation

- [Socket.IO Setup](SOCKET_IO_SERVER_SETUP.md) - Critical server configuration
- [WebSocket URL Fix](WEBSOCKET_URL_FIX.md) - Environment variable setup
- [Live Calls Registration Fix](LIVE_CALLS_REGISTRATION_FIX.md) - Call tracking system
- [Business Type Other Field](BUSINESS_TYPE_OTHER_FIELD.md) - Signup form enhancement
- [Survey Feature](CUSTOMER_SURVEY_FEATURE.md) - Customer feedback system

## License

Proprietary - All rights reserved

## Support

For issues or questions, contact the development team.
