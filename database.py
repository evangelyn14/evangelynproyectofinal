from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client: AsyncIOMotorClient = None
db = None

async def connect_db():
    global client, db
    client = AsyncIOMotorClient(settings.mongo_uri)
    db = client[settings.db_name]
    await create_indexes()
    print(f"✅ Conectado a MongoDB: {settings.db_name}")

async def close_db():
    global client
    if client:
        client.close()
        print("🔌 Desconectado de MongoDB")

async def create_indexes():
    # Usuarios
    await db.users.create_index("email", unique=True)
    await db.users.create_index("username", unique=True)
    # Actividades
    await db.activities.create_index("user_id")
    await db.activities.create_index("created_at")
    await db.activities.create_index([("category", 1), ("status", 1)])
    # Retos
    await db.challenges.create_index("community_id")
    await db.challenges.create_index("end_date")
    # Comunidades
    await db.communities.create_index("slug", unique=True)
    # Validaciones
    await db.validations.create_index([("activity_id", 1), ("validator_id", 1)], unique=True)

def get_db():
    return db
