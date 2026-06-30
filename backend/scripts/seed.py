"""Seed the database with sample users, reels, posts, stories and interactions
so the recommendation system is testable end-to-end without uploading media.

Run from the backend/ directory (with its venv + .env active):
    python -m scripts.seed

Idempotent: if the "demo" user already exists, it does nothing.

Demo login:  username  demo   password  password123
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.security import hash_password
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.post import Post
from app.models.reel import Reel
from app.models.social import Comment, Follow, Like, ReelLike, ReelView
from app.models.story import Story
from app.models.user import User

PASSWORD = "password123"

# Google's public sample videos — handy for local testing.
BASE = "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample"
VIDEOS = [
    f"{BASE}/BigBuckBunny.mp4",
    f"{BASE}/ElephantsDream.mp4",
    f"{BASE}/ForBiggerBlazes.mp4",
    f"{BASE}/ForBiggerEscapes.mp4",
    f"{BASE}/ForBiggerFun.mp4",
    f"{BASE}/ForBiggerJoyrides.mp4",
    f"{BASE}/Sintel.mp4",
    f"{BASE}/TearsOfSteel.mp4",
]


def img(seed: str, w: int = 600, h: int | None = None) -> str:
    h = h or w
    return f"https://picsum.photos/seed/{seed}/{w}/{h}"


def now_minus(hours: float) -> datetime:
    return datetime.now(timezone.utc) - timedelta(hours=hours)


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.scalar(select(User).where(User.username == "demo")):
            print('Already seeded ("demo" exists). Nothing to do.')
            return

        # --- Users ---
        def mkuser(username, full_name, bio):
            u = User(
                username=username,
                email=f"{username}@example.com",
                hashed_password=hash_password(PASSWORD),
                full_name=full_name,
                bio=bio,
                avatar_url=img(f"avatar-{username}", 200),
            )
            db.add(u)
            return u

        demo = mkuser("demo", "Demo User", "Just here to test recommendations 👀")
        alice = mkuser("alice", "Alice Travels", "✈️ chasing sunsets")
        bob = mkuser("bob", "Bob Eats", "food + fitness")
        carol = mkuser("carol", "Carol Beats", "🎧 music & cooking")
        dave = mkuser("dave", "Dave City", "city lights & gym")
        db.flush()

        # --- Reels (owner, caption with #hashtags, video idx, hours ago) ---
        reel_specs = [
            (alice, "Sunset in Bali 🌅 #travel #beach", 0, 30),
            (alice, "Best street tacos 🌮 #food", 1, 26),
            (bob, "Chasing waterfalls in Iceland #travel #nature", 2, 20),
            (bob, "5am run club 🏃 #fitness", 3, 16),
            (carol, "Homemade pasta night 🍝 #food #cooking", 4, 12),
            (carol, "Live DJ set 🎧 #music #nightlife", 5, 6),   # will go viral
            (dave, "Tokyo neon nights #travel #city", 6, 4),
            (dave, "Leg day 💪 #fitness #gym", 7, 2),
        ]
        reels = []
        for owner, caption, vidx, hours in reel_specs:
            r = Reel(
                user_id=owner.id,
                video_url=VIDEOS[vidx],
                thumbnail_url=img(f"reel-{vidx}", 400, 700),
                caption=caption,
                created_at=now_minus(hours),
            )
            db.add(r)
            reels.append(r)
        db.flush()
        R = {i + 1: reels[i] for i in range(len(reels))}  # 1-indexed for readability

        # --- Follows: demo follows alice & carol ---
        for target in (alice, carol):
            db.add(Follow(follower_id=demo.id, following_id=target.id))
        db.add(Follow(follower_id=bob.id, following_id=demo.id))

        # --- Reel likes (the taste signals) ---
        def rlike(user, reel):
            db.add(ReelLike(user_id=user.id, reel_id=reel.id))

        # demo likes two #travel reels -> topic profile = {travel, beach, city}
        rlike(demo, R[1])   # alice Bali #travel
        rlike(demo, R[7])   # dave Tokyo #travel
        # bob shares those two likes with demo -> "neighbor" (collaborative signal)
        rlike(bob, R[1])
        rlike(bob, R[7])
        rlike(bob, R[6])    # ...and likes carol's music reel -> collab boost to R6
        # R6 (carol music) becomes broadly popular
        for u in (alice, dave, demo):
            rlike(u, R[6])
        rlike(alice, R[3])
        rlike(carol, R[1])

        # --- Reel views (implicit feedback). Make R6 viral. ---
        def rview(user, reel, count):
            db.add(ReelView(user_id=user.id, reel_id=reel.id, count=count, watch_ms=count * 8000))

        for u in (alice, bob, carol, dave):
            rview(u, R[6], 6)
        rview(bob, R[3], 3)
        rview(alice, R[2], 2)
        # NOTE: demo has not viewed anything yet, so its recommended feed is full.

        # --- A few posts + stories so demo's home feed isn't empty ---
        posts = []
        for owner, seed, cap, hours in [
            (alice, "p-alice1", "Bali mornings ☀️ #travel", 28),
            (carol, "p-carol1", "Pasta from scratch 🍝", 10),
            (bob, "p-bob1", "Post-run fuel 🥑", 14),
        ]:
            p = Post(user_id=owner.id, image_url=img(seed, 700), caption=cap, created_at=now_minus(hours))
            db.add(p)
            posts.append(p)
        db.flush()
        db.add(Like(user_id=demo.id, post_id=posts[0].id))
        db.add(Comment(user_id=demo.id, post_id=posts[0].id, text="Stunning! 😍"))

        # Active stories (24h) from people demo follows
        for owner, seed in [(alice, "s-alice"), (carol, "s-carol")]:
            db.add(
                Story(
                    user_id=owner.id,
                    media_url=img(seed, 400, 700),
                    media_type="image",
                    created_at=now_minus(2),
                    expires_at=datetime.now(timezone.utc) + timedelta(hours=22),
                )
            )

        db.commit()
        print("Seeded 5 users, 8 reels, 3 posts, 2 stories, + likes/views/follows.")
        print(f"Log in as:  demo / {PASSWORD}   (also alice, bob, carol, dave)")
    finally:
        db.close()


if __name__ == "__main__":
    main()
