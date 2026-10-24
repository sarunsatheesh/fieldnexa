from motor.motor_asyncio import AsyncIOMotorClient
from pathlib import Path
import certifi
from .config import settings
from .mock_database import create_mock_database
from .tenant import TenantDatabase
from .utils.encryption_migration import migrate_sensitive_fields

client: AsyncIOMotorClient = None
db = None
db_mode = "disconnected"

MOCK_DB_PATH = Path(__file__).resolve().parents[1] / "fieldnexa_mock_db.json"


async def connect_db():
    global client, db, db_mode

    if settings.MONGODB_URL == 'mock' and settings.ENVIRONMENT == 'test':
        db = create_mock_database()
        db_mode = 'mock'
        return

    try:
        mongo_client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=5000,
            tlsCAFile=certifi.where(),
        )
        await mongo_client.admin.command("ping")

        client = mongo_client
        db = client[settings.DATABASE_NAME]
        await create_indexes()
        await migrate_sensitive_fields(db)
        db_mode = "mongo"
        print(f"[OK] Connected to MongoDB: {settings.DATABASE_NAME}")
    except Exception as exc:
        if settings.ENVIRONMENT == "production":
            print(f"[FATAL] MongoDB unavailable in production: {exc}")
            raise RuntimeError(
                f"Cannot start server: MongoDB is unavailable: {exc}"
            )
        client = None
        db = create_mock_database()
        db_mode = "mock"
        print(f"[WARN] MongoDB unavailable, falling back to mock database: {exc}")


async def close_db():
    global client, db_mode
    if client and db_mode == "mongo":
        client.close()
        print("[OK] MongoDB connection closed")


async def create_indexes():
    # Companies
    await db.companies.create_index("company_id", unique=True)
    await db.companies.create_index("company_code", unique=True)
    # Users
    await db.users.create_index("username", unique=True)
    # Staff
    await db.staff.create_index("phone_number")
    # Customers
    await db.customers.create_index("phone_lookup_hash")
    await db.customers.create_index("customer_key_lookup_hash")
    await db.customers.create_index("customer_key", unique=True)
    # Jobs
    await db.jobs.create_index("job_id", unique=True)
    await db.jobs.create_index([("customer_id", 1), ("status", 1)])
    await db.jobs.create_index("assigned_staff_id")
    # Daily Updates
    await db.daily_updates.create_index("job_id")
    # Attendance
    await db.attendance.create_index([("staff_id", 1), ("date", 1)])
    # Billing
    await db.billing.create_index("job_id", unique=True)


def get_db():
    if db is None:
        return None
    return TenantDatabase(db)


def get_db_mode():
    return db_mode
