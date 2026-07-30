from fastapi import HTTPException, UploadFile

MAX_IMAGE_BYTES = 10 * 1024 * 1024
IMAGE_SIGNATURES = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"GIF87a": "image/gif",
    b"GIF89a": "image/gif",
    b"RIFF": "image/webp",
}


async def read_valid_image(file: UploadFile) -> bytes:
    if file.content_type not in {"image/jpeg", "image/png", "image/gif", "image/webp"}:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, GIF, or WebP images are allowed")
    image_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if not image_bytes or len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="File must be an image no larger than 10MB")
    detected = next((mime for signature, mime in IMAGE_SIGNATURES.items() if image_bytes.startswith(signature)), None)
    if not detected or detected != file.content_type:
        raise HTTPException(status_code=415, detail="Uploaded file content does not match its image type")
    return image_bytes
