from pymongo.errors import DuplicateKeyError


async def insert_daily_attendance(db, document):
    # Mongo's unique _id protects concurrent inserts without reindexing legacy days.
    key = {"staff_id": document["staff_id"], "date": document["date"]}
    try:
        await db.attendance.insert_one({**document, "_id": f"{key['date']}:{key['staff_id']}"})
    except DuplicateKeyError:
        if await db.attendance.find_one(key):
            return False
        raise
    return True
