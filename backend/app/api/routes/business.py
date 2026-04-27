from fastapi import APIRouter, Depends, UploadFile, File, Form
from typing import List, Optional
from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.business_profile import BusinessProfileCreate
from app.services.upload_service import upload_logo, upload_business_images
from bson import ObjectId
from datetime import datetime
import json

router = APIRouter(prefix="/api/business", tags=["business"])

@router.post("/upload")
async def upload_files(
    logo:   Optional[UploadFile] = File(None),
    images: Optional[List[UploadFile]] = File(None),
    current_user=Depends(get_current_user),
):
    logo_url = ""
    img_urls = []
    
    try:
        if logo:
            # Read logo file and upload to Cloudinary
            logo_bytes = await logo.read()
            print(f"DEBUG - Uploading logo, size: {len(logo_bytes)} bytes")
            logo_url = await upload_logo(logo_bytes, current_user["_id"])
            print(f"DEBUG - Logo uploaded successfully: {logo_url}")
        
        if images:
            # Read image files and upload to Cloudinary
            image_bytes_list = []
            for img in images:
                img_bytes = await img.read()
                image_bytes_list.append(img_bytes)
            print(f"DEBUG - Uploading {len(image_bytes_list)} images")
            img_urls = await upload_business_images(image_bytes_list, current_user["_id"])
            print(f"DEBUG - Images uploaded successfully: {img_urls}")
            
    except Exception as e:
        print(f"DEBUG - Upload failed: {str(e)}")
        print(f"DEBUG - Error type: {type(e)}")
        import traceback
        traceback.print_exc()
        # Fallback to placeholder if upload fails
        if logo:
            logo_url = f"https://via.placeholder.com/200x200/2563eb/ffffff?text=Upload+Failed"
        if images:
            img_urls = [f"https://via.placeholder.com/400x300/f3f4f6/6b7280?text=Upload+Failed+{i+1}" for i in range(len(images))]
    
    return {"logo_url": logo_url, "images": img_urls}

@router.post("/profile")
async def save_profile(data: BusinessProfileCreate, current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode without database
        return {"success": True, "message": "Profile saved in development mode"}
    
    doc = data.dict()
    doc.update({"user_id": current_user["_id"], "verified": False, "created_at": datetime.utcnow(), "updated_at": datetime.utcnow()})
    await db.business_profiles.replace_one({"user_id": current_user["_id"]}, doc, upsert=True)
    # Mark onboarding complete
    await db.users.update_one({"_id": ObjectId(current_user["_id"])}, {"$set": {"onboarding_complete": True}})
    return {"success": True}

@router.get("/profile")
async def get_profile(current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode - return mock profile
        return {
            "business_name": "Demo Business",
            "tagline": "Your business tagline",
            "description": "Demo business description",
            "established_year": 2020,
            "employee_count": "1-10",
            "website": "https://demo.com",
            "street": "123 Demo Street",
            "city": "Demo City",
            "state": "Demo State",
            "pincode": "123456",
            "country": "India",
            "owner_name": "Demo Owner",
            "owner_phone": "1234567890",
            "designation": "Owner",
            "gstin": "",
            "logo_url": "https://via.placeholder.com/200x200/2563eb/ffffff?text=Logo",
            "images": []
        }
    
    profile = await db.business_profiles.find_one({"user_id": current_user["_id"]})
    if not profile:
        return {}
    profile["_id"] = str(profile["_id"])
    return profile

@router.put("/profile")
async def update_profile(data: BusinessProfileCreate, current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode without database
        return {"success": True, "message": "Profile updated in development mode"}
    
    doc = data.dict()
    doc["updated_at"] = datetime.utcnow()
    await db.business_profiles.update_one({"user_id": current_user["_id"]}, {"$set": doc})
    return {"success": True}
