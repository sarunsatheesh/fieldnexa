import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def get_users():
    uri = "mongodb+srv://fieldnexa:YCMBiDliPNGjEZr7@cluster0.l2k16eb.mongodb.net/fieldnexa_db?retryWrites=true&w=majority&appName=Cluster0"
    client = AsyncIOMotorClient(uri)
    db = client.fieldnexa_db
    print("Finding technicians...")
    cursor = db.users.find({"role": "technician"}).limit(5)
    async for user in cursor:
        print(f"Username: {user['username']}, Full Name: {user.get('full_name', 'N/A')}")
    
    print("\nFinding admins...")
    cursor = db.users.find({"role": "admin"}).limit(5)
    async for user in cursor:
        print(f"Username: {user['username']}, Full Name: {user.get('full_name', 'N/A')}")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(get_users())
