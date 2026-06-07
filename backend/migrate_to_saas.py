import asyncio
import sys
from pathlib import Path

# Add backend directory to sys.path to allow absolute imports
backend_dir = Path(__file__).resolve().parent
sys.path.append(str(backend_dir))

from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings
from app.utils.timezone import today_ist_str, now_ist_str

ISOLATED_COLLECTIONS = [
    "users",
    "staff",
    "customers",
    "jobs",
    "daily_updates",
    "attendance",
    "attendance_allowances",
    "billing",
    "inventory",
    "inventory_transactions",
    "job_inventory_usage",
    "notifications",
    "push_tokens",
    "leaves",
    "tasks",
    "lookups"
]

async def run_migration():
    print(f"Connecting to MongoDB: {settings.MONGODB_URL}")
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DATABASE_NAME]

    try:
        # Pinging connection
        await client.admin.command('ping')
        print("Connected successfully to database cluster.")
    except Exception as e:
        print(f"Connection failed: {e}")
        print("Using local mock JSON migration instead...")
        # If database is mock, we can handle it via file rewrite
        mock_db_path = backend_dir / "fieldnexa_mock_db.json"
        if mock_db_path.exists():
            import json
            data = json.loads(mock_db_path.read_text(encoding="utf-8"))
            
            # Create default company
            companies = data.setdefault("companies", [])
            has_default = any(c.get("company_id") == "default_company" for c in companies)
            if not has_default:
                companies.append({
                    "company_id": "default_company",
                    "company_name": "FieldNexa Default Company",
                    "company_code": "default",
                    "logo": None,
                    "email": "admin@fieldnexa.com",
                    "phone": "+91 9000000001",
                    "address": "Default Address",
                    "gst_number": None,
                    "subscription_plan": "trial",
                    "max_technicians": 2,
                    "trial_start_date": today_ist_str(),
                    "trial_end_date": "2036-12-31",
                    "is_active": True,
                    "created_at": now_ist_str(),
                })
            
            # Associate records
            for coll in ISOLATED_COLLECTIONS:
                for item in data.setdefault(coll, []):
                    if "company_id" not in item:
                        item["company_id"] = "default_company"
            
            # Counters
            counters = data.setdefault("counters", [])
            new_counters = []
            for cnt in counters:
                _id = cnt.get("_id", "")
                if _id.startswith("job_") and not _id.startswith("job_default_company_"):
                    new_id = _id.replace("job_", "job_default_company_", 1)
                    cnt["_id"] = new_id
                new_counters.append(cnt)
            data["counters"] = new_counters
            
            mock_db_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            print("Successfully migrated mock JSON database.")
            return

    # 1. Create default company if not exists
    default_company = await db.companies.find_one({"company_id": "default_company"})
    if not default_company:
        print("Creating default company...")
        await db.companies.insert_one({
            "company_id": "default_company",
            "company_name": "FieldNexa Default Company",
            "company_code": "default",
            "logo": None,
            "email": "admin@fieldnexa.com",
            "phone": "+91 9000000001",
            "address": "Default Address",
            "gst_number": None,
            "subscription_plan": "trial",
            "max_technicians": 2,
            "trial_start_date": today_ist_str(),
            "trial_end_date": "2036-12-31",
            "is_active": True,
            "created_at": now_ist_str(),
        })
        print("Default company created successfully in MongoDB.")
    else:
        print("Default company already exists.")

    # 2. Add company_id: "default_company" to all isolated collections where company_id is missing or null
    for collection_name in ISOLATED_COLLECTIONS:
        coll = db[collection_name]
        count = await coll.count_documents({"company_id": {"$exists": False}})
        if count > 0:
            print(f"Updating {count} documents in collection '{collection_name}'...")
            result = await coll.update_many(
                {"company_id": {"$exists": False}},
                {"$set": {"company_id": "default_company"}}
            )
            print(f"Updated {result.modified_count} documents in '{collection_name}'.")
        else:
            print(f"Collection '{collection_name}' is already fully migrated.")

    # 3. Handle counters
    counters = await db.counters.find({}).to_list(1000)
    for cnt in counters:
        _id = cnt.get("_id")
        if _id.startswith("job_") and not _id.startswith("job_default_company_"):
            new_id = _id.replace("job_", "job_default_company_", 1)
            existing = await db.counters.find_one({"_id": new_id})
            if existing:
                await db.counters.update_one({"_id": new_id}, {"$max": {"seq": cnt.get("seq", 0)}})
            else:
                await db.counters.insert_one({"_id": new_id, "seq": cnt.get("seq", 0)})
            await db.counters.delete_one({"_id": _id})
            print(f"Migrated counter {_id} to {new_id}")

    print("Migration finished!")
    client.close()

if __name__ == "__main__":
    asyncio.run(run_migration())
