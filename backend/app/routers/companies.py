from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from ..auth.utils import require_admin
from ..database import get_db
from ..tenant import get_company_id
from ..utils.cloudinary_helper import upload_image_bytes
from ..utils.upload_validation import read_valid_image
from ..models.company import CompanyUpdate

router = APIRouter(prefix="/companies", tags=["Companies"])

@router.get("/settings")
async def get_company_settings(current_user: dict = Depends(require_admin)):
    db = get_db()
    company_id = get_company_id()
    if not company_id:
        raise HTTPException(status_code=400, detail="No active company context")
    company = await db.companies.find_one({"company_id": company_id})
    if not company:
        raise HTTPException(status_code=404, detail="Company settings not found")
    company.pop("_id", None)
    return company

@router.put("/settings")
async def update_company_settings(data: CompanyUpdate, current_user: dict = Depends(require_admin)):
    db = get_db()
    company_id = get_company_id()
    if not company_id:
        raise HTTPException(status_code=400, detail="No active company context")
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    
    result = await db.companies.find_one_and_update(
        {"company_id": company_id},
        {"$set": update_data},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Company not found")
    result.pop("_id", None)
    return result

@router.post("/logo")
async def upload_company_logo(file: UploadFile = File(...), current_user: dict = Depends(require_admin)):
    db = get_db()
    company_id = get_company_id()
    if not company_id:
        raise HTTPException(status_code=400, detail="No active company context")
    
    image_bytes = await read_valid_image(file)
    url = await upload_image_bytes(image_bytes, folder="fieldnexa/logos")
    await db.companies.update_one({"company_id": company_id}, {"$set": {"logo": url}})
    return {"logo": url}
