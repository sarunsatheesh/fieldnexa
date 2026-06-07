import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def update_hash():
    uri = "mongodb+srv://fieldnexa:YCMBiDliPNGjEZr7@cluster0.l2k16eb.mongodb.net/fieldnexa_db?retryWrites=true&w=majority&appName=Cluster0"
    client = AsyncIOMotorClient(uri)
    db = client.fieldnexa_db
    
    username = "chikku"
    # This is the hash generated using the backend's own passlib logic
    correct_hash = "$2b$12$p9AooD/U3WDjFO4lvly12IknsrOGHNLUuDIZUE.nIQYxNv72"
    
    print(f"Updating hash for {username}...")
    result = await db.users.update_one(
        {"username": username},
        {"$set": {"password_hash": correct_hash, "status": "active"}}
    )
    
    if result.modified_count > 0:
        print("✅ Correct hash applied!")
    else:
        print("ℹ️ Hash was already correct or update failed.")
        
    client.close()

if __name__ == "__main__":
    asyncio.run(update_hash())
