import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import sys
import os

# Add current directory to path so we can import app
sys.path.append(os.getcwd())

from app.auth.utils import hash_password

async def fix_login():
    uri = "mongodb+srv://fieldnexa:YCMBiDliPNGjEZr7@cluster0.l2k16eb.mongodb.net/fieldnexa_db?retryWrites=true&w=majority&appName=Cluster0"
    client = AsyncIOMotorClient(uri)
    db = client.fieldnexa_db
    
    username = "chikku"
    password = "password123"
    
    new_hash = hash_password(password)
    print(f"Generated new hash: {new_hash}")
    print(f"Hash length: {len(new_hash)}")
    
    if len(new_hash) < 60:
        print("⚠️ Warning: Hash seems too short!")
    
    result = await db.users.update_one(
        {"username": username},
        {"$set": {"password_hash": new_hash, "status": "active"}}
    )
    
    if result.modified_count > 0:
        print("✅ Password hash updated successfully using backend logic!")
    else:
        print("ℹ️ Update skipped (maybe hash was already identical).")
        
    client.close()

if __name__ == "__main__":
    asyncio.run(fix_login())
