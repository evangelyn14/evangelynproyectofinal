from fastapi import APIRouter, Depends, HTTPException, Query, status
from datetime import datetime
from bson import ObjectId
from typing import Optional

from app.database import get_db
from app.auth import get_current_user
from app.models import ActivityCreate, ActivityOut, ActivityFeed, ValidationCreate, ActivityCategory
from app.services.badge_service import check_and_award_badges

router = APIRouter(prefix="/api/activities", tags=["Activities"])

def _fmt(act: dict, user: dict) -> dict:
    """Convierte documento MongoDB → dict serializable."""
    return {**act, "id": str(act["_id"]), "_id": None}

# ─── Publicar logro ───────────────────────────────────────────────────────────

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_activity(data: ActivityCreate, current_user=Depends(get_current_user)):
    db  = get_db()
    doc = {
        **data.model_dump(),
        "user_id":      str(current_user["_id"]),
        "username":     current_user["username"],
        "display_name": current_user["display_name"],
        "avatar_url":   current_user.get("avatar_url"),
        "status":       "pending",
        "validations":  0,
        "rejections":   0,
        "comments":     [],
        "created_at":   datetime.utcnow(),
    }
    result = await db.activities.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    return doc

# ─── Feed público ─────────────────────────────────────────────────────────────

@router.get("/feed", response_model=ActivityFeed)
async def get_feed(
    page:     int = Query(1, ge=1),
    limit:    int = Query(20, ge=1, le=50),
    category: Optional[ActivityCategory] = None,
    status:   Optional[str] = None,
):
    db     = get_db()
    skip   = (page - 1) * limit
    query  = {}
    if category: query["category"] = category
    if status:   query["status"]   = status

    total  = await db.activities.count_documents(query)
    cursor = db.activities.find(query).sort("created_at", -1).skip(skip).limit(limit)
    acts   = []
    async for a in cursor:
        a["id"] = str(a["_id"])
        acts.append(a)

    return {"activities": acts, "total": total, "page": page, "has_more": (skip + limit) < total}

# ─── Mis actividades ──────────────────────────────────────────────────────────

@router.get("/me")
async def my_activities(current_user=Depends(get_current_user)):
    db     = get_db()
    cursor = db.activities.find({"user_id": str(current_user["_id"])}).sort("created_at", -1)
    result = []
    async for a in cursor:
        a["id"] = str(a["_id"])
        result.append(a)
    return result

# ─── Detalle de actividad ─────────────────────────────────────────────────────

@router.get("/{activity_id}")
async def get_activity(activity_id: str):
    db  = get_db()
    act = await db.activities.find_one({"_id": ObjectId(activity_id)})
    if not act:
        raise HTTPException(404, "Actividad no encontrada")
    act["id"] = str(act["_id"])
    return act

# ─── Validar / rechazar actividad ─────────────────────────────────────────────

@router.post("/{activity_id}/validate")
async def validate_activity(
    activity_id: str,
    data: ValidationCreate,
    current_user=Depends(get_current_user),
):
    db  = get_db()
    act = await db.activities.find_one({"_id": ObjectId(activity_id)})
    if not act:
        raise HTTPException(404, "Actividad no encontrada")

    # No puedes validar tu propia actividad
    if act["user_id"] == str(current_user["_id"]):
        raise HTTPException(400, "No puedes validar tu propia actividad")

    # Verificar si ya validó
    existing = await db.validations.find_one({
        "activity_id":  activity_id,
        "validator_id": str(current_user["_id"]),
    })
    if existing:
        raise HTTPException(400, "Ya validaste esta actividad")

    # Guardar validación
    val_doc = {
        "activity_id":  activity_id,
        "validator_id": str(current_user["_id"]),
        "username":     current_user["username"],
        "is_valid":     data.is_valid,
        "comment":      data.comment,
        "created_at":   datetime.utcnow(),
    }
    await db.validations.insert_one(val_doc)

    # Actualizar contadores
    field = "validations" if data.is_valid else "rejections"
    await db.activities.update_one({"_id": ObjectId(activity_id)}, {"$inc": {field: 1}})

    # Refrescar y cambiar status si llega a 2 validaciones
    act = await db.activities.find_one({"_id": ObjectId(activity_id)})
    if act["validations"] >= 2 and act["status"] == "pending":
        await db.activities.update_one({"_id": ObjectId(activity_id)}, {"$set": {"status": "validated"}})
        # Sumar al contador del dueño
        await db.users.update_one(
            {"_id": ObjectId(act["user_id"])},
            {"$inc": {"total_validated_activities": 1}},
        )
        # Revisar insignias
        owner = await db.users.find_one({"_id": ObjectId(act["user_id"])})
        await check_and_award_badges(db, owner)

    return {"message": "Validación registrada", "field": field}

# ─── Comentar actividad ───────────────────────────────────────────────────────

@router.post("/{activity_id}/comment")
async def comment_activity(
    activity_id: str,
    comment: str,
    current_user=Depends(get_current_user),
):
    db  = get_db()
    act = await db.activities.find_one({"_id": ObjectId(activity_id)})
    if not act:
        raise HTTPException(404, "Actividad no encontrada")

    comment_doc = {
        "user_id":      str(current_user["_id"]),
        "username":     current_user["username"],
        "avatar_url":   current_user.get("avatar_url"),
        "text":         comment,
        "created_at":   datetime.utcnow().isoformat(),
    }
    await db.activities.update_one(
        {"_id": ObjectId(activity_id)},
        {"$push": {"comments": comment_doc}},
    )
    return {"message": "Comentario agregado"}
