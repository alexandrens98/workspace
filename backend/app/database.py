from motor.motor_asyncio import AsyncIOMotorClient
from app.config import MONGO_URI, MONGO_DB

client: AsyncIOMotorClient | None = None


def get_db():
    return client[MONGO_DB]


async def connect():
    global client
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[MONGO_DB]
    await db.users.create_index("email", unique=True)
    await db.users.create_index("slug", unique=True, sparse=True)
    await db.galleries.create_index([("sport", 1), ("event_date", -1)])
    await db.galleries.create_index("photographer_id")
    await db.galleries.create_index("slug")
    await db.photos.create_index("gallery_id")
    await db.photos.create_index("photographer_id")
    await db.favorites.create_index([("user_id", 1), ("photo_id", 1)], unique=True)
    await db.orders.create_index("buyer_id")
    await db.orders.create_index("mp_payment_id")
    await db.reviews.create_index([("photographer_id", 1)])
    await db.face_embeddings.create_index("photo_id")
    await db.face_embeddings.create_index("user_id")


async def disconnect():
    global client
    if client:
        client.close()
        client = None
