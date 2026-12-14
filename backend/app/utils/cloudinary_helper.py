import cloudinary
import cloudinary.uploader
import base64
from fastapi import HTTPException, UploadFile
import io
from ..config import settings


def configure_cloudinary():
    if settings.CLOUDINARY_CLOUD_NAME:
        cloudinary.config(
            cloud_name=settings.CLOUDINARY_CLOUD_NAME,
            api_key=settings.CLOUDINARY_API_KEY,
            api_secret=settings.CLOUDINARY_API_SECRET,
            secure=True
        )


async def upload_image_base64(base64_data: str, folder: str = "fieldnexa") -> str:
    """Validate and upload a Base64 photo without storing it in MongoDB."""
    if "," in base64_data:
        base64_data = base64_data.split(",")[1]

    if len(base64_data) > 6990508:
        raise HTTPException(413, "Image must be 5 MB or smaller")
    try:
        contents = base64.b64decode(base64_data, validate=True)
    except ValueError:
        raise HTTPException(400, "Invalid encoded image")
    return await upload_image_bytes(contents, folder)


async def read_image_upload(file: UploadFile) -> bytes:
    signatures = {"image/jpeg": b"\xff\xd8\xff", "image/png": b"\x89PNG\r\n\x1a\n"}
    signature = signatures.get(file.content_type)
    if not signature or not (file.filename or "").lower().endswith((".jpg", ".jpeg", ".png")):
        raise HTTPException(status_code=400, detail="Only JPG and PNG files are allowed")
    contents = await file.read(5 * 1024 * 1024 + 1)
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image must be 5 MB or smaller")
    if not contents.startswith(signature):
        raise HTTPException(status_code=400, detail="Image does not match its declared type")
    return contents


async def upload_image_bytes(image_bytes: bytes, folder: str = "fieldnexa") -> str:
    """Upload raw image bytes to Cloudinary."""
    if len(image_bytes) > 5 * 1024 * 1024:
        raise HTTPException(413, "Image must be 5 MB or smaller")
    if not image_bytes.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")):
        raise HTTPException(400, "Only JPG and PNG files are allowed")
    if not all((settings.CLOUDINARY_CLOUD_NAME, settings.CLOUDINARY_API_KEY, settings.CLOUDINARY_API_SECRET)):
        raise HTTPException(503, "Photo storage is not configured")
    configure_cloudinary()
    result = cloudinary.uploader.upload(
        image_bytes,
        folder=folder,
        resource_type="image"
    )
    return result["secure_url"]
