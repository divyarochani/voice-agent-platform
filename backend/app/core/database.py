from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from app.core.config import settings

# Async client (for FastAPI)
async_client: AsyncIOMotorClient = None
async_db = None

# Sync client (for Celery tasks)
sync_client: MongoClient = None
sync_db = None

async def connect_db():
    global async_client, async_db
    try:
        async_client = AsyncIOMotorClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
        async_db = async_client[settings.MONGODB_DB]
        # Test the connection
        await async_client.admin.command('ping')
        # Create indexes
        await async_db.users.create_index("email", unique=True)
        await async_db.agents.create_index([("user_id", 1), ("status", 1)])
        await async_db.leads.create_index([("agent_id", 1), ("status", 1)])
        await async_db.call_logs.create_index([("agent_id", 1), ("created_at", -1)])
        print(f"✅ Connected to MongoDB: {settings.MONGODB_DB}")
    except Exception as e:
        print(f"⚠️  MongoDB connection failed: {e}")
        print("⚠️  Running in development mode without database")
        async_client = None
        async_db = None

async def disconnect_db():
    if async_client:
        async_client.close()

def get_db():
    if async_db is None:
        print("⚠️  Database not available - running in development mode")
        return None
    return async_db

def get_sync_db():
    global sync_client, sync_db
    if sync_db is None:
        try:
            # Use shorter timeout and retry logic for webhooks
            sync_client = MongoClient(
                settings.MONGODB_URI, 
                serverSelectionTimeoutMS=3000,  # Shorter timeout
                connectTimeoutMS=3000,
                socketTimeoutMS=3000,
                maxPoolSize=10,
                retryWrites=True
            )
            sync_db = sync_client[settings.MONGODB_DB]
            # Test connection
            sync_client.admin.command('ping')
            print("✅ Sync MongoDB connection established")
        except Exception as e:
            print(f"⚠️  Sync MongoDB connection failed: {e}")
            return None
    
    # Test if existing connection is still alive
    try:
        sync_client.admin.command('ping')
        return sync_db
    except Exception as e:
        print(f"⚠️  Sync MongoDB connection lost, reconnecting: {e}")
        # Reset and try to reconnect
        sync_client = None
        sync_db = None
        return get_sync_db()  # Recursive call to reconnect
