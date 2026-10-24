from fastapi import HTTPException
from ..tenant import get_company_id


async def check_technician_limit(db, role, status='active', existing=None):
    if role != 'technician' or status != 'active':
        return
    if existing and existing.get('role') == role and existing.get('status') == status:
        return
    company_id = get_company_id()
    if not company_id:
        return
    company = await db.companies.find_one({'company_id': company_id})
    maximum = (company or {}).get('max_technicians', 2)
    count = await db.users.count_documents({'role': 'technician', 'status': 'active'})
    if count >= maximum:
        raise HTTPException(400, f'Technician limit reached. Your subscription plan allows a maximum of {maximum} technicians.')
