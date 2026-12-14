from collections import defaultdict
import re
from .amounts import decimal_value, money
from .inventory_serials import catalog_serials, quarantined_serials


def value_stock(stock, issued_keys):
    quantity = max(0, stock["current_quantity"])
    serials = set(catalog_serials(stock)) - issued_keys - quarantined_serials(stock)
    if catalog_serials(stock) or "receipt_serial_costs" in stock:
        costs = [row["unit_cost"] for row in stock.get("receipt_serial_costs", []) if row["serial"].casefold() in serials]
        if len(serials) > quantity:
            return 0, quantity
        return money(sum(map(decimal_value, costs))), quantity - len(costs)
    cost = stock.get("receipt_weighted_cost")
    return (money(decimal_value(quantity) * decimal_value(cost)), 0) if cost is not None else (0, quantity)


async def stock_valuation(db):
    stocks = await db.inventory.find({"status": "active"}).to_list(None)
    by_barcode, by_model = defaultdict(set), defaultdict(set)
    if any(catalog_serials(stock) for stock in stocks):
        async for usage in db.job_inventory_usage.find(
            {"serial_number": {"$type": "string"}}, {"barcode": 1, "model_number": 1, "serial_number": 1},
        ):
            serial = usage["serial_number"].strip().casefold()
            by_barcode[usage.get("barcode")].add(serial)
            if usage.get("model_number"):
                by_model[usage["model_number"].strip().casefold()].add(serial)
    rows = []
    for stock in stocks:
        barcode = stock["barcode"]
        issued = by_barcode[barcode] | by_model[(stock.get("model_number") or "").strip().casefold()]
        value, unknown = value_stock(stock, issued)
        rows.append({"barcode": barcode, "verified_value": round(value, 2), "unverified_quantity": unknown,
                     "quarantined_quantity": sum(row["quantity"] for row in stock.get("quarantine", []))})
    return {"verified_value": money(sum(decimal_value(row["verified_value"]) for row in rows)),
            "unverified_items": sum(row["unverified_quantity"] > 0 for row in rows), "rows": rows}


async def available_serials(db, stock, session=None):
    barcode = stock["barcode"]
    known = catalog_serials(stock)
    issued = set()
    if known:
        identity = [{"barcode": barcode}]
        model = (stock.get("model_number") or "").strip()
        if model:
            identity.append({"model_number": {"$regex": f"^{re.escape(model)}$", "$options": "i"}})
        usage = await db.job_inventory_usage.find({"$or": identity, "serial_number": {"$type": "string"}}, session=session).to_list(None)
        issued = {row["serial_number"].strip().casefold() for row in usage}
    available = {key: serial for key, serial in known.items() if key not in issued and key not in quarantined_serials(stock)}
    return available
