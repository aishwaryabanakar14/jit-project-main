# Recommendation Service (ML)

A standalone FastAPI microservice that ranks reels for a user. It reads the same
database the backend writes to, runs the hybrid recommender, and returns ranked
reel IDs + reasons. The main backend (`/reels/recommended`) calls this and
hydrates the IDs into full reel objects for the frontend.

```
Frontend ──HTTP──▶ Backend (8000) ──HTTP──▶ Recommendsys / ML (8001) ──reads──▶ DB
```

## Algorithm

For a user, score each candidate reel by a weighted blend of normalized signals:

| Signal | Source |
|---|---|
| **Trending** | `(likes·3 + views)` × 48h recency half-life |
| **Follow** | author is followed |
| **Author affinity** | how many of that author's reels the user liked |
| **Topic** | overlap of reel `#hashtags` with the user's liked hashtags |
| **Collaborative** | reels liked by users with shared likes ("similar taste") |
| **Explore** | small random term for diversity |

Already-seen reels are excluded (with a fallback). Each result carries a human
`reason`. Pure SQL + Python — no ML libraries. Upgradeable to caption embeddings
or matrix factorization (ALS) without changing the API.

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | liveness check |
| GET | `/recommend/reels?user_id=&limit=` | ranked `{reel_id, score, reason}` items |

## Run

```bash
cd recommendsys
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # point DATABASE_URL at the SAME DB as the backend
uvicorn app.main:app --reload --port 8001
```

It never creates or writes tables — the backend owns the schema; this service
only reads. Make sure the backend has started at least once (so the tables and
`reel_likes` / `reel_views` exist), or run the seed script in `../backend`.
