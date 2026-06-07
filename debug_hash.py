import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def check():
    uri = "mongodb+srv://fieldnexa:YCMBiDliPNGjEZr7@cluster0.l2k16eb.mongodb.net/fieldnexa_db?retryWrites=true&w=majority&appName=Cluster0"
    client = AsyncIOMotorClient(uri)
    db = client.fieldnexa_db
    user = await db.users.find_one({"username": "chikku"})
    if user:
        h = user["password_hash"]
        print(f"Hash: |{h}|")
        print(f"Length: {len(h)}")
    else:
        print("User not found")
    client.close()

if __name__ == "__main__":
    asyncio.run(check())
