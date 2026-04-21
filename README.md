# 🌿 Unplugged API

Backend de **Unplugged** — red social de hábitos saludables y actividades offline.

**Stack:** Python 3.11 · FastAPI · MongoDB (Motor async) · JWT Auth

---

## 🗂 Estructura del proyecto

```
unplugged-api/
├── app/
│   ├── main.py            ← Entry point FastAPI
│   ├── config.py          ← Variables de entorno
│   ├── database.py        ← Conexión MongoDB + índices
│   ├── auth.py            ← JWT + hashing + dependencia current_user
│   ├── models.py          ← Todos los schemas Pydantic
│   ├── routers/
│   │   ├── auth.py        ← POST /register  POST /login
│   │   ├── activities.py  ← CRUD logros + validación social
│   │   ├── challenges.py  ← Retos colectivos + leaderboard
│   │   ├── communities.py ← Comunidades temáticas
│   │   └── users.py       ← Perfil + follow/unfollow + insignias
│   └── services/
│       └── badge_service.py ← Lógica automática de insignias
├── requirements.txt
└── .env.example
```

---

## ⚡ Setup rápido

```bash
# 1. Clonar e instalar dependencias
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Configurar variables de entorno
cp .env.example .env
# Edita .env con tu MONGO_URI y SECRET_KEY

# 3. Levantar el servidor
uvicorn app.main:app --reload --port 8000
```

Docs interactivas → http://localhost:8000/docs

---

## 🗄 Colecciones MongoDB

| Colección            | Descripción                                      |
|----------------------|--------------------------------------------------|
| `users`              | Perfiles, seguidores, insignias, comunidades     |
| `activities`         | Logros publicados por usuarios                   |
| `validations`        | Quién validó/rechazó cada actividad              |
| `challenges`         | Retos colectivos                                 |
| `challenge_progress` | Progreso de cada usuario en cada reto            |
| `communities`        | Comunidades temáticas                            |
| `badges`             | Catálogo de insignias                            |
| `follows`            | Relaciones follower → following                  |

---

## 🔌 Endpoints principales

### Auth
| Método | Ruta                  | Descripción             |
|--------|-----------------------|-------------------------|
| POST   | /api/auth/register    | Registrar usuario       |
| POST   | /api/auth/login       | Login → JWT token       |

### Actividades (Logros)
| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| POST   | /api/activities/                  | Publicar logro (requiere auth)     |
| GET    | /api/activities/feed              | Feed público (filtrable)           |
| GET    | /api/activities/me                | Mis actividades                    |
| GET    | /api/activities/{id}              | Detalle de actividad               |
| POST   | /api/activities/{id}/validate     | Validar o rechazar actividad       |
| POST   | /api/activities/{id}/comment      | Comentar actividad                 |

### Retos Colectivos
| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| POST   | /api/challenges/                  | Crear reto                         |
| GET    | /api/challenges/                  | Listar retos activos               |
| POST   | /api/challenges/{id}/join         | Unirse a un reto                   |
| PATCH  | /api/challenges/{id}/progress     | Actualizar progreso                |
| GET    | /api/challenges/{id}/leaderboard  | Ranking del reto                   |

### Comunidades
| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| POST   | /api/communities/                 | Crear comunidad                    |
| GET    | /api/communities/                 | Listar comunidades                 |
| GET    | /api/communities/{id}             | Detalle                            |
| POST   | /api/communities/{id}/join        | Unirse                             |
| POST   | /api/communities/{id}/leave       | Salir                              |

### Usuarios
| Método | Ruta                    | Descripción                        |
|--------|-------------------------|------------------------------------|
| GET    | /api/users/me           | Mi perfil completo                 |
| GET    | /api/users/{username}   | Perfil público                     |
| GET    | /api/users/{username}/activities | Actividades validadas      |
| POST   | /api/users/{id}/follow  | Seguir usuario                     |
| DELETE | /api/users/{id}/follow  | Dejar de seguir                    |
| GET    | /api/users/me/badges    | Mis insignias                      |

---

## 🏅 Sistema de Insignias

Las insignias se otorgan **automáticamente** tras cada actividad validada.

| Insignia              | Criterio                        | Tier     |
|-----------------------|---------------------------------|----------|
| 🌱 Primer Paso        | 1 actividad validada            | Bronze   |
| 🔥 Racha de 5         | 5 actividades validadas         | Bronze   |
| 🤝 Constructor        | Unirse a 3 comunidades          | Bronze   |
| 💪 Hábito Formado     | 20 actividades validadas        | Silver   |
| 🏆 Retador            | Completar 1 reto colectivo      | Silver   |
| ✨ Estrella Social     | 10 seguidores                   | Silver   |
| ⭐ Estilo de Vida      | 50 actividades validadas        | Gold     |

Para agregar nuevas insignias, solo edita `app/services/badge_service.py`.

---

## 🔑 Flujo de validación social

1. Usuario publica actividad → `status: pending`
2. Otros usuarios votan `is_valid: true/false`
3. Al llegar a **2 validaciones** → `status: validated`
4. Se suma al contador del usuario
5. Se revisan insignias automáticamente

---

## 🧩 Categorías de actividades

`sport` · `mindfulness` · `hobby` · `social` · `nature` · `nutrition` · `sleep`

---

## 📅 Próximos pasos (semana 2)

- [ ] Notifications (WebSocket o polling)
- [ ] Subida de imágenes (Cloudinary o S3)
- [ ] Feed personalizado (solo siguiendo)
- [ ] Buscador de usuarios y comunidades
- [ ] Estadísticas de tiempo sin pantalla
