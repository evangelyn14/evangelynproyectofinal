from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime
from bson import ObjectId

from app.database import get_db
from app.auth import get_current_user
from app.models import ChallengeCreate, ChallengeStatus

router = APIRouter(prefix="/api/challenges", tags=["Challenges"])

def _determine_status(start: datetime, end: datetime) -> str:
    now = datetime.utcnow()
    if now < start:  return ChallengeStatus.upcoming
    if now > end:    return ChallengeStatus.finished
    return ChallengeStatus.active

# ─── Crear reto ───────────────────────────────────────────────────────────────

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_challenge(data: ChallengeCreate, current_user=Depends(get_current_user)):
    db  = get_db()
    doc = {
        **data.model_dump(),
        "creator_id":       str(current_user["_id"]),
        "status":           _determine_status(data.start_date, data.end_date),
        "participants":     0,
        "completed_count":  0,
        "created_at":       datetime.utcnow(),
    }
    result = await db.challenges.insert_one(doc)
    doc["id"] = str(result.inserted_id)
    return doc

# ─── Listar retos activos ─────────────────────────────────────────────────────

@router.get("/")
async def list_challenges(status: str = "active"):
    db     = get_db()
    cursor = db.challenges.find({"status": status}).sort("created_at", -1)
    result = []
    async for c in cursor:
        c["id"] = str(c["_id"])
        result.append(c)
    return result

# ─── Unirse a un reto ─────────────────────────────────────────────────────────

@router.post("/{challenge_id}/join")
async def join_challenge(challenge_id: str, current_user=Depends(get_current_user)):
    db        = get_db()
    challenge = await db.challenges.find_one({"_id": ObjectId(challenge_id)})
    if not challenge:
        raise HTTPException(404, "Reto no encontrado")
    if challenge["status"] == ChallengeStatus.finished:
        raise HTTPException(400, "Este reto ya terminó")

    user_id  = str(current_user["_id"])
    existing = await db.challenge_progress.find_one({"challenge_id": challenge_id, "user_id": user_id})
    if existing:
        raise HTTPException(400, "Ya estás participando en este reto")

    progress_doc = {
        "challenge_id":  challenge_id,
        "user_id":       user_id,
        "goal_value":    challenge["goal_value"],
        "current_value": 0,
        "completed":     False,
        "joined_at":     datetime.utcnow(),
        "completed_at":  None,
    }
    await db.challenge_progress.insert_one(progress_doc)
    await db.challenges.update_one({"_id": ObjectId(challenge_id)}, {"$inc": {"participants": 1}})
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$addToSet": {"challenge_ids": challenge_id}})

    return {"message": "Te uniste al reto 🎯"}

# ─── Actualizar progreso ──────────────────────────────────────────────────────

@router.patch("/{challenge_id}/progress")
async def update_progress(
    challenge_id: str,
    value: int,
    current_user=Depends(get_current_user),
):
    db       = get_db()
    user_id  = str(current_user["_id"])
    progress = await db.challenge_progress.find_one({"challenge_id": challenge_id, "user_id": user_id})
    if not progress:
        raise HTTPException(404, "No estás participando en este reto")
    if progress["completed"]:
        raise HTTPException(400, "Ya completaste este reto 🏆")

    new_value = min(progress["current_value"] + value, progress["goal_value"])
    completed = new_value >= progress["goal_value"]
    update    = {"current_value": new_value, "completed": completed}
    if completed:
        update["completed_at"] = datetime.utcnow()
        await db.challenges.update_one({"_id": ObjectId(challenge_id)}, {"$inc": {"completed_count": 1}})

    await db.challenge_progress.update_one(
        {"challenge_id": challenge_id, "user_id": user_id},
        {"$set": update},
    )
    return {
        "current_value": new_value,
        "goal_value":    progress["goal_value"],
        "completed":     completed,
        "message":       "¡Reto completado! 🏆" if completed else "Progreso actualizado",
    }

# ─── Leaderboard del reto ─────────────────────────────────────────────────────

@router.get("/{challenge_id}/leaderboard")
async def leaderboard(challenge_id: str):
    db     = get_db()
    cursor = db.challenge_progress.find({"challenge_id": challenge_id}).sort("current_value", -1).limit(50)
    board  = []
    rank   = 1
    async for entry in cursor:
        user = await db.users.find_one({"_id": ObjectId(entry["user_id"])}, {"username": 1, "display_name": 1, "avatar_url": 1})
        board.append({
            "rank":          rank,
            "user_id":       entry["user_id"],
            "username":      user["username"] if user else "?",
            "display_name":  user.get("display_name", "") if user else "?",
            "avatar_url":    user.get("avatar_url") if user else None,
            "current_value": entry["current_value"],
            "goal_value":    entry["goal_value"],
            "completed":     entry["completed"],
        })
        rank += 1
    return board
