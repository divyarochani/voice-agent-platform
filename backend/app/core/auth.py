from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings
from app.core.database import get_db

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer  = HTTPBearer(auto_error=False)  # Don't auto-raise 403, let us handle it

def hash_password(password: str) -> str:
    return pwd_ctx.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_ctx.verify(plain, hashed)

def create_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    return jwt.encode({"sub": user_id, "exp": expire}, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db=Depends(get_db)
):
    from bson import ObjectId
    import logging
    logger = logging.getLogger(__name__)
    
    # Check if credentials were provided
    if credentials is None:
        logger.error("🔐 No Authorization header provided")
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    try:
        logger.info(f"🔐 Auth attempt - Token received: {credentials.credentials[:20]}...")
        payload = jwt.decode(credentials.credentials, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        logger.info(f"🔐 Token decoded - user_id: {user_id}")
        if not user_id:
            logger.error("🔐 Token has no user_id (sub)")
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError as e:
        logger.error(f"🔐 JWT decode error: {e}")
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    if db is None:
        # Development mode without database
        logger.info(f"🔐 Database is None - development mode")
        if user_id.startswith("dev_user_"):
            email = user_id.replace("dev_user_", "").replace("_", "@", 1).replace("_", ".")
            logger.info(f"🔐 Dev mode user authenticated: {email}")
            return {
                "_id": user_id,
                "email": email,
                "business_name": "Demo Business",
                "business_type": "Demo",
                "plan": "free",
                "onboarding_complete": True,
                "created_at": datetime.utcnow(),
            }
        logger.error(f"🔐 Dev mode but user_id doesn't start with dev_user_: {user_id}")
        raise HTTPException(status_code=401, detail="User not found")

    try:
        # Try to find user by ObjectId first, then by email
        logger.info(f"🔐 Looking up user in database: {user_id}")
        user = None
        if len(user_id) == 24:  # ObjectId length
            try:
                user = await db.users.find_one({"_id": ObjectId(user_id)})
                logger.info(f"🔐 User found by ObjectId: {user is not None}")
            except Exception as oid_err:
                logger.warning(f"🔐 ObjectId lookup failed: {oid_err}")
        
        # If not found by ObjectId, try by email
        if not user:
            logger.info(f"🔐 Trying email lookup: {user_id}")
            user = await db.users.find_one({"email": user_id})
            logger.info(f"🔐 User found by email: {user is not None}")
            
        if not user:
            logger.error(f"🔐 User not found in database: {user_id}")
            raise HTTPException(status_code=401, detail="User not found")
        
        user["_id"] = str(user["_id"])
        logger.info(f"🔐 User authenticated successfully: {user.get('email')}")
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"🔐 Database lookup error: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed")
