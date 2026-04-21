from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime
from bson import ObjectId

from app.database import get_db
from app.auth import get_current_user
from app.models import CommunityCreate

router = APIRouter(prefix="/api/communities", tags=["Communities"])

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_community(data: CommunityCreate, current_user=Depends(get_current_user)):
    db  = get_db()
    if await db.communities.find_one({"slug": data.slug}):
        raise HTTPException(400, "El slug ya está en uso")

    doc = {
        **data.model_dump(),
        "creator_id": str(current_user["_id"]),
        "members":    1,
        "created_at": datetime.utcnow(),
    }
    result = await db.communities.insert_one(doc)
    # Unirse automáticamente al crearla
    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$addToSet": {"community_ids": str(result.inserted_id)}},
    )
    doc["id"] = str(result.inserted_id)
    return doc

@router.get("/")
async def list_communities(category: str = None):
    db    = get_db()
    query = {"category": category} if category else {}
    cursor = db.communities.find(query).sort("members", -1)
    result = []
    async for c in cursor:
        c["id"] = str(c["_id"])
        result.append(c)
    return result

@router.get("/{community_id}")
async def get_community(community_id: str):
    db   = get_db()
    comm = await db.communities.find_one({"_id": ObjectId(community_id)})
    if not comm:
        raise HTTPException(404, "Comunidad no encontrada")
    comm["id"] = str(comm["_id"])
    return comm

@router.post("/{community_id}/join")
async def join_community(community_id: str, current_user=Depends(get_current_user)):
    db   = get_db()
    comm = await db.communities.find_one({"_id": ObjectId(community_id)})
    if not comm:
        raise HTTPException(404, "Comunidad no encontrada")

    user_communities = current_user.get("community_ids", [])
    if community_id in user_communities:
        raise HTTPException(400, "Ya eres miembro de esta comunidad")

    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$addToSet": {"community_ids": community_id}},
    )
    await db.communities.update_one({"_id": ObjectId(community_id)}, {"$inc": {"members": 1}})
    return {"message": "Te uniste a la comunidad 🌱"}

@router.post("/{community_id}/leave")
async def leave_community(community_id: str, current_user=Depends(get_current_user)):
    db = get_db()
    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$pull": {"community_ids": community_id}},
    )
    await db.communities.update_one({"_id": ObjectId(community_id)}, {"$inc": {"members": -1}})
    return {"message": "Saliste de la comunidad"}
