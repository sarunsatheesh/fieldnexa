from .amc import price_bill
from .amounts import decimal_value, money
from .invoice_lock import invoice_locked


async def _compute_material_amount(db, job_id: str, usage_docs=None, prices=None) -> float:
    if usage_docs is None:
        usage_docs = await db.job_inventory_usage.find({"job_id": job_id}).to_list(None)
    if not usage_docs:
        return 0.0

    total = decimal_value(0)
    for usage in usage_docs:
        qty = decimal_value(usage.get("quantity_used"))
        if qty <= 0:
            continue
        unit_amount = usage.get("unit_selling_price")
        if unit_amount is None and prices is not None:
            unit_amount = prices.get(usage.get("barcode"), 0)
        elif unit_amount is None:
            inv_item = await db.inventory.find_one({"barcode": usage.get("barcode")})
            unit_amount = (inv_item or {}).get("selling_price")
        total += qty * decimal_value(unit_amount)
    return money(total)


async def reconcile_materials(db, billing: dict, usage=None, prices=None) -> dict:
    if invoice_locked(billing):
        return billing
    # Preserve the service charge while incorporating subsequently verified items.
    if usage is None:
        usage = await db.job_inventory_usage.find({"job_id": billing["job_id"]}).to_list(None)
    if not usage:
        return billing
    material = await _compute_material_amount(db, billing["job_id"], usage, prices)
    service = billing.get("service_amount")
    if service is None or (not service and billing.get("invoice_amount", 0) > billing.get("material_amount", 0)):
        service = max(0, float(billing.get("invoice_amount", 0) or 0) - float(billing.get("material_amount", 0) or 0))
    corrected = {**billing, "material_amount": material, "service_amount": float(service),
                 "invoice_amount": money(decimal_value(material) + decimal_value(service))}
    if billing.get("amc_benefits"):
        corrected["material_gross_amount"] = material
        corrected = price_bill(corrected, billing["amc_benefits"])
    return corrected
