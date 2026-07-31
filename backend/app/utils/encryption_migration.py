from .field_crypto import decrypt_fields, encrypt_fields, hash_lookup
from .id_generator import make_customer_key


STAFF_ENCRYPTED_FIELDS = {
    "name", "phone_number", "dob", "email_id", "address",
    "emergency_contact_name", "emergency_contact_phone",
    "bank_account_holder", "bank_account_number", "bank_ifsc",
    "pan_number", "aadhaar_number",
}

CUSTOMER_ENCRYPTED_FIELDS = {
    "customer_name", "phone_number", "alternative_phone_number",
    "location", "map_location", "customer_key",
}


async def migrate_sensitive_fields(db) -> None:
    staff_rows = await db.staff.find({}).to_list(10000)
    for staff in staff_rows:
        plain = decrypt_fields(staff, STAFF_ENCRYPTED_FIELDS)
        encrypted = encrypt_fields({field: plain.get(field) for field in STAFF_ENCRYPTED_FIELDS if field in plain}, STAFF_ENCRYPTED_FIELDS)
        if encrypted:
            await db.staff.update_one({"_id": staff["_id"]}, {"$set": encrypted})

    customer_rows = await db.customers.find({}).to_list(10000)
    for customer in customer_rows:
        plain = decrypt_fields(customer, CUSTOMER_ENCRYPTED_FIELDS)
        update = {field: plain.get(field) for field in CUSTOMER_ENCRYPTED_FIELDS if field in plain}
        if plain.get("phone_number"):
            update["phone_lookup_hash"] = hash_lookup(plain.get("phone_number"))
        if plain.get("customer_key"):
            update["customer_key"] = plain.get("customer_key")
            update["customer_key_lookup_hash"] = hash_lookup(plain.get("customer_key"))
        elif plain.get("phone_number") and plain.get("customer_name"):
            customer_key = make_customer_key(plain.get("phone_number"), plain.get("customer_name"))
            update["customer_key"] = customer_key
            update["customer_key_lookup_hash"] = hash_lookup(customer_key)
        update = encrypt_fields(update, CUSTOMER_ENCRYPTED_FIELDS)
        if update:
            await db.customers.update_one({"_id": customer["_id"]}, {"$set": update})
