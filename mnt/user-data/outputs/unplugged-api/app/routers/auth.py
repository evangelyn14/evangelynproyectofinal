from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from bson import ObjectId

from app.database import get_db
from app.models import UserCreate, UserLogin, Token, UserPublic
from app.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Auth"])

def user_to_public(u: dict) -> UserPublic:
    return UserPublic(
        id=str(u["_id"]),
        username=u["username"],
        display_name=u["display_name"],
        bio=u.get("bio"),
        avatar_url=u.get("avatar_url"),
        badge_ids=[str(b) for b in u.get("badge_ids", [])],
        followers=u.get("followers", 0),
        following=u.get("following", 0),
        total_validated_activities=u.get("total_validated_activities", 0),
        joined_at=u["joined_at"],
    )

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate):
    db = get_db()

    if await db.users.find_one({"email": data.email}):
        raise HTTPException(400, "El correo ya está registrado")
    if await db.users.find_one({"username": data.username}):
        raise HTTPException(400, "El username ya está en uso")

    user_doc = {
        "username":     data.username,
        "email":        data.email,
        "password":     hash_password(data.password),
        "display_name": data.display_name,
        "bio":          data.bio,
        "avatar_url":   data.avatar_url,
        "badge_ids":    [],
        "community_ids": [],
        "challenge_ids": [],
        "followers":    0,
        "following":    0,
        "total_validated_activities": 0,
        "screen_time_goal": None,
        "joined_at":    datetime.utcnow(),
    }
    result = await db.users.insert_one(user_doc)
    user_doc["_id"] = result.inserted_id

    token = create_access_token({"sub": str(result.inserted_id)})
    return Token(access_token=token, user=user_to_public(user_doc))

@router.post("/login", response_model=Token)
async def login(data: UserLogin):
    db   = get_db()
    user = await db.users.find_one({"email": data.email})

    if not user or not verify_password(data.password, user["password"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales incorrectas")

    token = create_access_token({"sub": str(user["_id"])})
    return Token(access_token=token, user=user_to_public(user))
