from .id_generator import generate_customer_id, make_customer_key
from .timezone import today_ist_str


def _format_customer(c: dict) -> dict:
    return {
        "customer_id": c["customer_id"],
        "branches": c.get("branches") or [],
        "customer_name": c["customer_name"],
        "nickname": c.get("nickname") or None,
        "phone_number": c["phone_number"],
        "alternative_phone_number": c.get("alternative_phone_number"),
        "location": c.get("location"),
        "map_location": c.get("map_location"),
        "site_type": c.get("site_type"),
        "first_request_date": c.get("first_request_date"),
        "latest_request_date": c.get("latest_request_date"),
        "total_jobs": c.get("total_jobs", 0),
        "receive_notifications": c.get("receive_notifications", True),
        "customer_key": c["customer_key"],
    }


async def ensure_customer(db, data):
    customer_key = make_customer_key(data.phone_number, data.customer_name)

    existing = await db.customers.find_one({"customer_key": customer_key})
    if existing:
        if data.nickname is not None and data.nickname.strip() != (existing.get("nickname") or ""):
            nickname = data.nickname.strip()
            await db.customers.update_one({"customer_id": existing["customer_id"]}, {"$set": {"nickname": nickname}})
            await db.jobs.update_many({"customer_id": existing["customer_id"]}, {"$set": {"customer_nickname": nickname}})
            existing["nickname"] = nickname
        return _format_customer(existing)

    customer_doc = {
        "customer_id": generate_customer_id(),
        "customer_name": data.customer_name,
        "nickname": (data.nickname or "").strip(),
        "phone_number": data.phone_number,
        "alternative_phone_number": data.alternative_phone_number,
        "location": data.location,
        "map_location": data.map_location,
        "site_type": data.site_type,
        "first_request_date": today_ist_str(),
        "latest_request_date": today_ist_str(),
        "total_jobs": 0,
        "receive_notifications": data.receive_notifications if data.receive_notifications is not None else True,
        "customer_key": customer_key,
    }
    await db.customers.insert_one(customer_doc)
    return _format_customer(customer_doc)
