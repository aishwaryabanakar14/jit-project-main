# Instagram Clone — Backend

A FastAPI backend for a simple Instagram clone: auth (signup/login), profiles,
posts, stories, and reels. **Supabase** provides the Postgres database and the
object storage for photos/videos. Auth is handled in-app with JWT.

## Tech stack

- **FastAPI** — web framework
- **SQLAlchemy 2.0** (sync) + **psycopg2** — ORM / Postgres driver
- **Pydantic v2** + **pydantic-settings** — validation & config
- **python-jose** + **passlib[bcrypt]** — JWT & password hashing
- **supabase-py** — Supabase Storage uploads

## Project structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI app + startup (create tables)
│   ├── core/
│   │   ├── config.py           # Settings from .env (pydantic-settings)
│   │   └── security.py         # Password hashing + JWT
│   ├── db/
│   │   ├── base_class.py       # DeclarativeBase
│   │   ├── base.py             # Imports all models for metadata
│   │   ├── session.py          # Engine + SessionLocal
│   │   └── init_db.py          # create_all on startup
│   ├── models/                 # SQLAlchemy ORM models
│   │   ├── user.py  post.py  story.py  reel.py  social.py
│   ├── schemas/                # Pydantic request/response models
│   │   ├── user.py token.py post.py comment.py story.py reel.py
│   ├── crud/                   # DB access layer
│   │   ├── user.py post.py story.py reel.py social.py
│   ├── services/
│   │   └── storage.py          # Supabase Storage uploads
│   └── api/
│       ├── deps.py             # get_db, get_current_user
│       └── v1/
│           ├── router.py       # aggregates all routers
│           └── endpoints/      # auth, users, posts, stories, reels
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

### 1. Supabase

1. Create a project at [supabase.com](https://supabase.com).
2. **Database URL**: Project Settings → Database → *Connection string* → **URI**.
   Use the **Session pooler** (port `5432`). Replace `[YOUR-PASSWORD]`.
3. **Storage**: Storage → **New bucket** → name it `media` → mark it **Public**
   (so `get_public_url` links are directly viewable).
4. **API keys**: Project Settings → API → copy the **Project URL** and the
   **service_role** key (server-side secret).

### 2. Local environment

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # then fill in your values
```

Generate a JWT secret: `openssl rand -hex 32`

### 3. Run

```bash
uvicorn app.main:app --reload
```

Tables are created automatically on first start. Open the interactive docs at
**http://127.0.0.1:8000/docs**.

## API overview (prefix `/api/v1`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/signup` | — | Create account, returns JWT + user |
| POST | `/auth/login` | — | Login (form: `username`=username/email, `password`) → JWT |
| GET  | `/users/me` | ✅ | My profile (with counts) |
| PUT  | `/users/me` | ✅ | Update `full_name` / `bio` |
| POST | `/users/me/avatar` | ✅ | Upload avatar image |
| GET  | `/users/{username}` | ✅ | Public profile + follower/post counts |
| GET  | `/users/{username}/posts` | ✅ | A user's posts (profile grid) |
| POST | `/users/{user_id}/follow` | ✅ | Follow user |
| DELETE | `/users/{user_id}/follow` | ✅ | Unfollow user |
| POST | `/posts` | ✅ | Create post (multipart: `file`, `caption`) |
| GET  | `/posts/feed` | ✅ | Home feed (followed users + self) |
| GET  | `/posts/{id}` | ✅ | Single post |
| DELETE | `/posts/{id}` | ✅ | Delete own post |
| POST/DELETE | `/posts/{id}/like` | ✅ | Like / unlike |
| GET/POST | `/posts/{id}/comments` | ✅ | List / add comments |
| POST | `/stories` | ✅ | Upload story (image/video, 24h TTL) |
| GET  | `/stories` | ✅ | Active story tray (grouped by author) |
| POST | `/reels` | ✅ | Upload reel (multipart: `video`, `thumbnail?`, `caption`) |
| GET  | `/reels/recommended` | ✅ | **Personalized reel suggestions (recommender)** |
| GET  | `/reels` | ✅ | Chronological reels feed (Explore / fallback) |
| GET  | `/reels/user/{username}` | ✅ | A user's reels |
| POST/DELETE | `/reels/{id}/like` | ✅ | Like / unlike a reel |
| POST | `/reels/{id}/view` | ✅ | Record a watch event (`?watch_ms=`) — rec signal |

Authenticated requests send the header `Authorization: Bearer <access_token>`.

### Quick smoke test

```bash
# Sign up
curl -X POST http://127.0.0.1:8000/api/v1/auth/signup \
  -H 'Content-Type: application/json' \
  -d '{"username":"sathwik","email":"s@example.com","password":"secret123"}'

# Login (form-encoded)
curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -d 'username=sathwik&password=secret123'

# Create a post (use the token from above)
curl -X POST http://127.0.0.1:8000/api/v1/posts \
  -H "Authorization: Bearer <TOKEN>" \
  -F 'caption=My first post' \
  -F 'file=@/path/to/photo.jpg'
```

## Reel recommendation system

`GET /reels/recommended` returns a personalized reel feed from a hybrid recommender
(`app/services/recommender.py`). It blends several normalized signals per reel:

- **Trending** — `(likes·3 + views)` with a 48h recency half-life decay
- **Follow** — author is someone you follow
- **Author affinity** — how many of that author's reels you've liked
- **Topic** — overlap of the reel's caption `#hashtags` with hashtags you've liked
- **Collaborative** — reels liked by users who like what you like (shared-like weighting)
- **Explore** — a small random term for diversity

Each component is min-max normalized across the candidate pool, weighted, and summed.
Already-watched reels are excluded (with a fallback so the feed is never empty), and
each result carries a human `reason` (e.g. `"Popular right now"`, `"Based on #travel"`,
`"Liked by people with similar taste"`).

Signals are captured by two tables — `reel_likes` and `reel_views` (the latter
accumulates repeat-play counts) — fed by `POST /reels/{id}/like` and
`POST /reels/{id}/view`. It's pure SQL + Python (no ML dependencies) and can later be
upgraded to caption embeddings or matrix-factorization (ALS) without changing the API.

## Notes / next steps

- Tables are created via `Base.metadata.create_all` on startup. For real schema
  changes, add **Alembic** (the models are already structured for autogenerate).
- Stories expire by `expires_at`; expired rows are filtered out at read time.
  Add a periodic cleanup job if you want to delete them physically.
- The storage bucket is assumed **public**. For private media, switch
  `get_public_url` to signed URLs in `services/storage.py`.
