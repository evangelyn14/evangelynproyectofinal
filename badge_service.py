"""
Badge Service – se llama automáticamente tras cada actividad validada.
Agrega aquí nuevas insignias sin tocar otros archivos.
"""
from datetime import datetime
from bson import ObjectId

# Definición de todas las insignias del sistema
BADGES = [
    {
        "key":         "first_step",
        "name":        "Primer Paso",
        "description": "Publicaste tu primera actividad validada",
        "icon":        "🌱",
        "tier":        "bronze",
        "criteria":    "Tener 1 actividad validada",
        "check":       lambda u: u.get("total_validated_activities", 0) >= 1,
    },
    {
        "key":         "streak_5",
        "name":        "Racha de 5",
        "description": "Lograste 5 actividades validadas",
        "icon":        "🔥",
        "tier":        "bronze",
        "criteria":    "Tener 5 actividades validadas",
        "check":       lambda u: u.get("total_validated_activities", 0) >= 5,
    },
    {
        "key":         "streak_20",
        "name":        "Hábito Formado",
        "description": "20 actividades validadas — ¡ya es un hábito!",
        "icon":        "💪",
        "tier":        "silver",
        "criteria":    "Tener 20 actividades validadas",
        "check":       lambda u: u.get("total_validated_activities", 0) >= 20,
    },
    {
        "key":         "streak_50",
        "name":        "Estilo de Vida",
        "description": "50 actividades — el bienestar es tu estilo de vida",
        "icon":        "⭐",
        "tier":        "gold",
        "criteria":    "Tener 50 actividades validadas",
        "check":       lambda u: u.get("total_validated_activities", 0) >= 50,
    },
    {
        "key":         "community_builder",
        "name":        "Constructor de Comunidad",
        "description": "Te uniste a 3 comunidades",
        "icon":        "🤝",
        "tier":        "bronze",
        "criteria":    "Unirse a 3 o más comunidades",
        "check":       lambda u: len(u.get("community_ids", [])) >= 3,
    },
    {
        "key":         "challenger",
        "name":        "Retador",
        "description": "Completaste tu primer reto colectivo",
        "icon":        "🏆",
        "tier":        "silver",
        "criteria":    "Completar 1 reto colectivo",
        "check":       lambda u: u.get("completed_challenges", 0) >= 1,
    },
    {
        "key":         "social_star",
        "name":        "Estrella Social",
        "description": "Tienes 10 seguidores en la plataforma",
        "icon":        "✨",
        "tier":        "silver",
        "criteria":    "Conseguir 10 seguidores",
        "check":       lambda u: u.get("followers", 0) >= 10,
    },
]

async def check_and_award_badges(db, user: dict):
    """
    Revisa todos los criterios y otorga las insignias que el usuario
    aún no tiene pero ya merece.
    """
    earned_keys = set()

    # Obtener claves de insignias ya ganadas
    for badge_id in user.get("badge_ids", []):
        badge = await db.badges.find_one({"_id": ObjectId(str(badge_id))})
        if badge:
            earned_keys.add(badge["key"])

    newly_awarded = []

    for badge_def in BADGES:
        if badge_def["key"] in earned_keys:
            continue  # Ya la tiene

        if not badge_def["check"](user):
            continue  # Aún no la merece

        # Buscar o crear el documento de insignia en la colección
        badge_doc = await db.badges.find_one({"key": badge_def["key"]})
        if not badge_doc:
            result    = await db.badges.insert_one({
                "key":         badge_def["key"],
                "name":        badge_def["name"],
                "description": badge_def["description"],
                "icon":        badge_def["icon"],
                "tier":        badge_def["tier"],
                "criteria":    badge_def["criteria"],
            })
            badge_id  = result.inserted_id
        else:
            badge_id = badge_doc["_id"]

        # Asignar al usuario
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$addToSet": {"badge_ids": str(badge_id)}},
        )
        newly_awarded.append(badge_def["name"])

    return newly_awarded  # Útil para notificaciones futuras
