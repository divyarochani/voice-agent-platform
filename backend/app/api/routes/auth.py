from fastapi import APIRouter, HTTPException, Depends
from app.models.user import UserCreate, UserLogin
from app.core.auth import hash_password, verify_password, create_token, get_current_user
from app.core.database import get_db
from datetime import datetime

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Add explicit OPTIONS handler for CORS preflight
@router.options("/signup")
async def signup_options():
    return {"message": "OK"}

@router.options("/login")
async def login_options():
    return {"message": "OK"}

@router.post("/signup")
async def signup(data: UserCreate, db=Depends(get_db)):
    if db is None:
        # Development mode without database
        user_id = "dev_user_" + data.email.replace("@", "_").replace(".", "_")
        token = create_token(user_id)
        user = {
            "_id": user_id,
            "email": data.email,
            "business_name": data.business_name,
            "business_type": data.business_type,
            "business_type_other": data.business_type_other,
            "plan": "free",
            "onboarding_complete": False,
            "created_at": datetime.utcnow(),
        }
        return {"token": token, "user": user}
    
    if await db.users.find_one({"email": data.email}):
        raise HTTPException(400, "Email already registered")
    doc = {
        "email":                data.email,
        "password":             hash_password(data.password),
        "business_name":        data.business_name,
        "business_type":        data.business_type,
        "business_type_other":  data.business_type_other,
        "plan":                 "free",
        "onboarding_complete":  False,
        "created_at":           datetime.utcnow(),
    }
    result = await db.users.insert_one(doc)
    user_id = str(result.inserted_id)
    token = create_token(user_id)
    return {"token": token, "user": {**doc, "_id": user_id, "password": None}}

@router.post("/login")
async def login(data: UserLogin, db=Depends(get_db)):
    if db is None:
        # Development mode without database
        user_id = "dev_user_" + data.email.replace("@", "_").replace(".", "_")
        token = create_token(user_id)
        user = {
            "_id": user_id,
            "email": data.email,
            "business_name": "Demo Business",
            "business_type": "Demo",
            "business_type_other": None,
            "plan": "free",
            "onboarding_complete": True,
            "created_at": datetime.utcnow(),
        }
        return {"token": token, "user": user}
    
    user = await db.users.find_one({"email": data.email})
    if not user:
        raise HTTPException(401, "Email not registered. Please sign up first.")
    if not verify_password(data.password, user["password"]):
        raise HTTPException(401, "Incorrect password. Please try again.")
    
    user["_id"] = str(user["_id"])
    token = create_token(user["_id"])
    user.pop("password", None)
    return {"token": token, "user": user}

@router.get("/me")
async def me(current_user=Depends(get_current_user)):
    if current_user is None:
        raise HTTPException(401, "Authentication required")
    current_user.pop("password", None)
    return current_user
