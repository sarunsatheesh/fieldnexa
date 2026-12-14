from ..utils.stock_view import available_serials, stock_valuation, value_stock
from hashlib import sha256
import json
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth.utils import require_admin, require_admin_or_manager
from ..database import get_db
from ..utils.id_generator import generate_transaction_id
from ..utils.inventory_costs import weighted_cost
from ..utils.inventory_serials import catalog_serials, ensure_serial_unissued, quarantined_serials
from ..utils.inventory_writes import inventory_transaction
from ..utils.timezone import now_ist_str

router = APIRouter(prefix="/inventory", tags=["Inventory Controls"])




@router.get("/valuation")
async def valuation(_=Depends(require_admin_or_manager)):
    return await stock_valuation(get_db())




class StockAction(BaseModel):
    version: str = Field(min_length=64, max_length=64)
    quantity: float = Field(ge=0, le=1000000, allow_inf_nan=False)
    serial_numbers: list[str] = Field(default_factory=list, max_length=1000)
    reason: str = Field(min_length=1, max_length=500)


class ReleaseAction(BaseModel):
    version: str = Field(min_length=64, max_length=64)
    reason: str = Field(min_length=1, max_length=500)




async def stock_state(db, barcode, session=None):
    stock = await db.inventory.find_one({"barcode": barcode, "status": "active"}, session=session)
    if not stock:
        raise HTTPException(404, "Active stock item not found")
    known = catalog_serials(stock)
    quarantine = stock.get("quarantine", [])
    available = await available_serials(db, stock, session)
    version = sha256(json.dumps(stock, sort_keys=True, default=str).encode()).hexdigest()
    return stock, available, {
        "version": version, "quantity": stock["current_quantity"], "item_name": stock["item_name"],
        "serialized": bool(known or "receipt_serial_costs" in stock or quarantined_serials(stock)),
        "serial_numbers": list(available.values()),
        "quarantine": [{key: row[key] for key in ("id", "quantity", "serial_numbers", "reason", "created_at")} for row in quarantine],
    }


@router.get("/{barcode}/stock-control")
async def get_stock_control(barcode: str, _=Depends(require_admin)):
    return (await stock_state(get_db(), barcode))[2]


def cleaned_serials(values):
    serials = {value.strip().casefold(): value.strip() for value in values}
    if len(serials) != len(values) or any(not key or len(key) > 256 for key in serials):
        raise HTTPException(400, "Serials must be nonempty and unique")
    return serials


async def apply_control(db, session, barcode, data, user, action, batch_id=None):
    stock, available, before = await stock_state(db, barcode, session)
    if before["version"] != data.version:
        raise HTTPException(409, "Stock changed. Reload and review the count before saving.")
    reason = data.reason.strip()
    if not reason:
        raise HTTPException(400, "Enter a reason")
    now = now_ist_str()
    known = catalog_serials(stock)
    quarantine = list(stock.get("quarantine", []))
    fields = {"updated_at": now}
    costs = list(stock.get("receipt_serial_costs", []))
    if action == "release":
        batch = next((entry for entry in quarantine if entry["id"] == batch_id), None)
        if not batch:
            raise HTTPException(404, "Quarantine entry not found")
        if await db.warranty_service.find_one({"barcode": barcode, "quarantine_id": batch_id, "$or": [
            {"status": {"$in": ["awaiting_dispatch", "sent", "under_service", "ready"]}},
            {"outcome": {"$in": ["replaced", "credited"]}},
        ]}, session=session):
            raise HTTPException(409, "This warranty batch cannot be released while dispatched or after replacement or credit")
        serials = cleaned_serials(batch["serial_numbers"])
        if serials.keys() & known.keys():
            raise HTTPException(409, "Quarantined serial is already recorded in stock")
        for serial in sorted(serials.values(), key=str.casefold):
            await ensure_serial_unissued(db, session, stock.get("model_number"), barcode, serial)
        delta = batch["quantity"]
        known.update(serials)
        costs.extend(batch.get("serial_costs", []))
        if not serials:
            fields["receipt_weighted_cost"] = weighted_cost(max(0, before["quantity"]), stock.get("receipt_weighted_cost"), delta, batch.get("weighted_cost"))
        quarantine.remove(batch)
    else:
        serials = cleaned_serials(data.serial_numbers)
        if (before["serialized"] or serials) and len(serials) != data.quantity:
            raise HTTPException(400, "Enter one serial per unit counted or quarantined")
        if action == "quarantine":
            if not data.quantity or data.quantity > before["quantity"] or not serials.keys() <= available.keys():
                raise HTTPException(409, "Only available stock can be quarantined")
            delta = -data.quantity
            quarantine.append({"id": uuid4().hex, "quantity": data.quantity, "serial_numbers": list(serials.values()),
                               "reason": reason, "created_at": now, "weighted_cost": stock.get("receipt_weighted_cost"),
                               "serial_costs": [row for row in costs if row["serial"].casefold() in serials]})
            for key in serials:
                known.pop(key)
            costs = [row for row in costs if row["serial"].casefold() not in serials]
        else:
            delta = data.quantity - before["quantity"]
            if serials.keys() & quarantined_serials(stock):
                raise HTTPException(409, "Do not include quarantined serials in available stock")
            for key in sorted(serials.keys() - available.keys()):
                await ensure_serial_unissued(db, session, stock.get("model_number"), barcode, serials[key], check_quarantine=True)
            if not delta and serials.keys() == available.keys():
                raise HTTPException(400, "No stock difference to record")
            for key in available.keys() - serials.keys():
                known.pop(key)
            known.update(serials)
            costs = [row for row in costs if row["serial"].casefold() in known]
            if delta > 0 and not serials:
                fields["receipt_weighted_cost"] = None
    if before["serialized"] or serials:
        fields.update(serial_numbers=list(known.values()), serial_number=", ".join(known.values()) or None, receipt_serial_costs=costs)
    fields["quarantine"] = quarantine
    after_quantity = round(before["quantity"] + delta, 6)
    await db.inventory.update_one({"_id": stock["_id"]}, {"$set": {**fields, "current_quantity": after_quantity}}, session=session)
    await db.inventory_transactions.insert_one({
        "_id": generate_transaction_id(), "inventory_item_id": str(stock["_id"]), "barcode": barcode,
        "transaction_type": {"reconcile": "stock_reconciled", "quarantine": "stock_quarantined", "release": "quarantine_released"}[action],
        "quantity_changed": round(delta, 6), "balance_after_transaction": after_quantity,
        "serial_numbers": list(serials.values()), "done_by_user_id": user["user_id"], "transaction_datetime": now,
        "remarks": reason, "serials_before": before["serial_numbers"],
    }, session=session)
    return {"quantity": after_quantity}


@router.post("/{barcode}/reconcile")
async def reconcile(barcode: str, data: StockAction, user=Depends(require_admin)):
    db = get_db()
    return await inventory_transaction(db, lambda session: apply_control(db, session, barcode, data, user, "reconcile"))


@router.post("/{barcode}/quarantine")
async def quarantine_stock(barcode: str, data: StockAction, user=Depends(require_admin)):
    db = get_db()
    return await inventory_transaction(db, lambda session: apply_control(db, session, barcode, data, user, "quarantine"))


@router.post("/{barcode}/quarantine/{batch_id}/release")
async def release_stock(barcode: str, batch_id: str, data: ReleaseAction, user=Depends(require_admin)):
    db = get_db()
    return await inventory_transaction(db, lambda session: apply_control(db, session, barcode, data, user, "release", batch_id))
