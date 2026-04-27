import cloudinary
import cloudinary.uploader
from app.core.config import settings
from typing import List
from fastapi import HTTPException

# Only configure Cloudinary if credentials are available
if settings.CLOUDINARY_CLOUD_NAME and settings.CLOUDINARY_API_KEY and settings.CLOUDINARY_API_SECRET:
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
    )
    CLOUDINARY_AVAILABLE = True
else:
    CLOUDINARY_AVAILABLE = False
    print("⚠️  Cloudinary credentials not found - running in development mode")

async def upload_image(file_bytes: bytes, folder: str = "kainskep_agent", public_id: str = None) -> str:
    """Upload image to Cloudinary, return secure URL."""
    if not CLOUDINARY_AVAILABLE:
        # Development mode - return mock URL
        return f"https://via.placeholder.com/400x300?text=Dev+Mode+Image"
    
    try:
        result = cloudinary.uploader.upload(
            file_bytes, folder=folder, public_id=public_id,
            transformation=[{"quality": "auto", "fetch_format": "auto"}]
        )
        return result["secure_url"]
    except Exception as e:
        raise HTTPException(500, f"Image upload failed: {str(e)}")

async def upload_logo(file_bytes: bytes, user_id: str) -> str:
    return await upload_image(file_bytes, folder="kainskep_agent/logos", public_id=f"logo_{user_id}")

async def upload_business_images(files: List[bytes], user_id: str) -> List[str]:
    urls = []
    for i, fb in enumerate(files):
        url = await upload_image(fb, folder="kainskep_agent/business", public_id=f"{user_id}_img_{i}")
        urls.append(url)
    return urls
