#!/usr/bin/env python3
"""
Correct way to start the backend server with Socket.IO support
"""
import subprocess
import sys

def start_server():
    """Start the server with socket_app for Socket.IO support"""
    
    print("=" * 60)
    print("🚀 Starting Kainskep Agent AI Backend Server")
    print("=" * 60)
    print()
    print("✅ Using socket_app for Socket.IO support")
    print("📡 Live call updates will work correctly")
    print()
    print("Server will start on: http://localhost:8000")
    print("API Docs available at: http://localhost:8000/docs")
    print()
    print("=" * 60)
    print()
    
    try:
        # Start uvicorn with socket_app
        subprocess.run([
            sys.executable, "-m", "uvicorn",
            "main:socket_app",  # ✅ CORRECT - includes Socket.IO
            "--reload",
            "--port", "8000",
            "--host", "0.0.0.0"
        ], check=True)
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped")
        sys.exit(0)
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    start_server()
