from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum

# ─── Enums ───────────────────────────────────────────────────────────────────

class ActivityCategory(str, Enum):
    sport       = "sport"        # Deporte / ejercicio
    mindfulness = "mindfulness"  # Meditación, yoga
    hobby       = "hobby"        # Lectura, pintura, música
    social      = "social"       # Actividades con otros
    nature      = "nature"       # Al aire libre
    nutrition   = "nutrition"    # Alimentación saludable
    sleep       = "sleep"        # Descanso y sueño

class ActivityStatus(str, Enum):
    pending   = "pending"    # Recién publicada, esperando validaciones
    validated = "validated"  # Tiene suficientes validaciones (≥2)
    rejected  = "rejected"   # Marcada como falsa por la comunidad

class ChallengeStatus(str, Enum):
    upcoming = "upcoming"
    active   = "active"
    finished = "finished"

class BadgeTier(str, Enum):
    bronze   = "bronze"
    silver   = "silver"
    gold     = "gold"
    platinum = "platinum"

# ─── User ─────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username:    str       = Field(..., min_length=3, max_length=30)
    email:       EmailStr
    password:    str       = Field(..., min_length=6)
    display_name: str      = Field(..., min_length=2, max_length=60)
    bio:         Optional[str] = None
    avatar_url:  Optional[str] = None

class UserLogin(BaseModel):
    email:    EmailStr
    password: str

class UserPublic(BaseModel):
    id:           str
    username:     str
    display_name: str
    bio:          Optional[str]
    avatar_url:   Optional[str]
    badge_ids:    List[str]    = []
    followers:    int          = 0
    following:    int          = 0
    total_validated_activities: int = 0
    joined_at:    datetime

class UserProfile(UserPublic):
    """Vista completa del perfil propio"""
    email:             str
    community_ids:     List[str] = []
    challenge_ids:     List[str] = []
    screen_time_goal:  Optional[int] = None  # minutos/día objetivo

# ─── Activity (Logro) ─────────────────────────────────────────────────────────

class ActivityCreate(BaseModel):
    title:       str             = Field(..., min_length=5, max_length=120)
    description: str             = Field(..., min_length=10, max_length=500)
    category:    ActivityCategory
    duration_minutes: Optional[int] = Field(None, ge=1, le=1440)
    media_url:   Optional[str]   = None    # foto / video como prueba
    location:    Optional[str]   = None
    challenge_id: Optional[str] = None     # Si pertenece a un reto

class ActivityOut(ActivityCreate):
    id:              str
    user_id:         str
    username:        str
    display_name:    str
    avatar_url:      Optional[str]
    status:          ActivityStatus = ActivityStatus.pending
    validations:     int            = 0
    rejections:      int            = 0
    comments:        List[dict]     = []
    created_at:      datetime

class ActivityFeed(BaseModel):
    activities: List[ActivityOut]
    total:      int
    page:       int
    has_more:   bool

# ─── Validation ───────────────────────────────────────────────────────────────

class ValidationCreate(BaseModel):
    activity_id: str
    is_valid:    bool = True           # True = validar, False = rechazar
    comment:     Optional[str] = None

class ValidationOut(ValidationCreate):
    id:           str
    validator_id: str
    username:     str
    created_at:   datetime

# ─── Challenge (Reto colectivo) ───────────────────────────────────────────────

class ChallengeCreate(BaseModel):
    title:        str  = Field(..., min_length=5, max_length=120)
    description:  str  = Field(..., min_length=10, max_length=800)
    category:     ActivityCategory
    goal_type:    str  = Field(..., description="steps | minutes | sessions | hours_offline")
    goal_value:   int  = Field(..., ge=1)
    start_date:   datetime
    end_date:     datetime
    community_id: Optional[str] = None
    max_participants: Optional[int] = None
    cover_url:    Optional[str] = None

class ChallengeOut(ChallengeCreate):
    id:               str
    creator_id:       str
    status:           ChallengeStatus
    participants:     int  = 0
    completed_count:  int  = 0   # Cuántos lo terminaron
    created_at:       datetime

class ChallengeProgress(BaseModel):
    challenge_id:  str
    user_id:       str
    current_value: int   = 0     # Progreso actual
    goal_value:    int            # Copia del goal para fácil acceso
    completed:     bool  = False
    joined_at:     datetime
    completed_at:  Optional[datetime] = None

# ─── Community ────────────────────────────────────────────────────────────────

class CommunityCreate(BaseModel):
    name:        str  = Field(..., min_length=3, max_length=80)
    description: str  = Field(..., min_length=10, max_length=600)
    category:    ActivityCategory
    slug:        str  = Field(..., min_length=3, max_length=50, pattern=r'^[a-z0-9-]+$')
    cover_url:   Optional[str] = None
    is_private:  bool = False

class CommunityOut(CommunityCreate):
    id:          str
    creator_id:  str
    members:     int       = 0
    created_at:  datetime

# ─── Badge (Insignia) ─────────────────────────────────────────────────────────

class BadgeOut(BaseModel):
    id:          str
    key:         str          # ej: "first_activity", "streak_7"
    name:        str
    description: str
    icon:        str          # emoji o nombre de icono
    tier:        BadgeTier
    criteria:    str          # texto legible del criterio

# ─── Tokens ───────────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user:         UserPublic
