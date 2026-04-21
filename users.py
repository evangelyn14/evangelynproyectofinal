from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId

from app.database import get_db
from app.auth import get_current_user

router = APIRouter(prefix="/api/users", tags=["Users"])

@router.get("/me")
async def get_my_profile(current_user=Depends(get_current_user)):
    user = dict(current_user)
    user["id"] = str(user["_id"])
    user.pop("password", None)
    return user

@router.get("/{username}")
async def get_profile(username: str):
    db   = get_db()
    user = await db.users.find_one({"username": username}, {"password": 0})
    if not user:
        raise HTTPException(404, "Usuario no encontrado")
    user["id"] = str(user["_id"])
    return user

@router.get("/{username}/activities")
async def user_activities(username: str):
    db   = get_db()
    user = await db.users.find_one({"username": username})
    if not user:
        raise HTTPException(404, "Usuario no encontrado")
    cursor = db.activities.find({"user_id": str(user["_id"]), "status": "validated"}).sort("created_at", -1)
    result = []
    async for a in cursor:
        a["id"] = str(a["_id"])
        result.append(a)
    return result

@router.post("/{user_id}/follow")
async def follow_user(user_id: str, current_user=Depends(get_current_user)):
    db = get_db()
    if user_id == str(current_user["_id"]):
        raise HTTPException(400, "No puedes seguirte a ti mismo")

    target = await db.users.find_one({"_id": ObjectId(user_id)})
    if not target:
        raise HTTPException(404, "Usuario no encontrado")

    already = await db.follows.find_one({"follower_id": str(current_user["_id"]), "following_id": user_id})
    if already:
        raise HTTPException(400, "Ya sigues a este usuario")

    await db.follows.insert_one({"follower_id": str(current_user["_id"]), "following_id": user_id})
    await db.users.update_one({"_id": current_user["_id"]}, {"$inc": {"following": 1}})
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$inc": {"followers": 1}})
    return {"message": "Siguiendo"}

@router.delete("/{user_id}/follow")
async def unfollow_user(user_id: str, current_user=Depends(get_current_user)):
    db = get_db()
    await db.follows.delete_one({"follower_id": str(current_user["_id"]), "following_id": user_id})
    await db.users.update_one({"_id": current_user["_id"]}, {"$inc": {"following": -1}})
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$inc": {"followers": -1}})
    return {"message": "Dejaste de seguir"}

@router.get("/me/badges")
async def my_badges(current_user=Depends(get_current_user)):
    db         = get_db()
    badge_ids  = [ObjectId(b) for b in current_user.get("badge_ids", [])]
    cursor     = db.badges.find({"_id": {"$in": badge_ids}})
    badges     = []
    async for b in cursor:
        b["id"] = str(b["_id"])
        badges.append(b)
    return badges
