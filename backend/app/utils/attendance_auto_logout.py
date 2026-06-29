import asyncio

from .timezone import IST, now_ist, today_ist_str


async def auto_checkout_loop(db):
    last_processed_date = None

    while True:
      try:
          current = now_ist()
          today = today_ist_str()
          if (current.hour, current.minute) >= (23, 59) and last_processed_date != today:
              checkout_time = current.replace(hour=23, minute=59, second=0, microsecond=0)
              await db.attendance.update_many(
                  {"date": today, "is_checked_out": False},
                  {"$set": {
                      "checkout_time": checkout_time.astimezone(IST).isoformat(),
                      "checkout_latitude": None,
                      "checkout_longitude": None,
                      "checkout_photo_url": None,
                      "checkout_remarks": "Auto checkout at 11:59 PM",
                      "is_checked_out": True,
                      "source": "auto_checkout_2359",
                  }},
              )
              last_processed_date = today
      except Exception as exc:
          print(f"[WARN] Auto checkout loop failed: {exc}")

      await asyncio.sleep(60)
