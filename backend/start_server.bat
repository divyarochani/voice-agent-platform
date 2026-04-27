@echo off
REM Windows batch script to start backend with Socket.IO support

echo ============================================================
echo Starting Kainskep Agent AI Backend Server
echo ============================================================
echo.
echo Using socket_app for Socket.IO support
echo Live call updates will work correctly
echo.
echo Server will start on: http://localhost:8000
echo API Docs available at: http://localhost:8000/docs
echo.
echo ============================================================
echo.

REM Start uvicorn with socket_app
uvicorn main:socket_app --reload --port 8000 --host 0.0.0.0
