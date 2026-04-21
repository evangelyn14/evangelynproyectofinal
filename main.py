from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import connect_db, close_db
from app.routers import auth, activities, challenges, communities, users

app = FastAPI(
    title="Unplugged API 🌿",
    description="Red social de hábitos saludables y actividades offline",
    version="1.0.0",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # URLs de React
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Lifecycle ────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    await connect_db()

@app.on_event("shutdown")
async def shutdown():
    await close_db()

# ─── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(activities.router)
app.include_router(challenges.router)
app.include_router(communities.router)
app.include_router(users.router)

@app.get("/")
async def root():
    return {"message": "Unplugged API 🌿 — ¡Bienvenido!"}

@app.get("/health")
async def health():
    return {"status": "ok"}
