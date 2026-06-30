# Instagram Clone — Frontend

A React (JavaScript) single-page app styled after Instagram. Talks to the
FastAPI backend in [`../backend`](../backend). **No Next.js** — plain React +
Vite + React Router.

## Tech stack

- **React 18** (JavaScript / JSX) + **Vite**
- **React Router v6** — routing
- **axios** — API client with JWT interceptor
- **react-icons** — Feather/Material outline icons (Instagram-style)
- Hand-written CSS (no UI framework) using an Instagram-like theme

## Features

- **Auth** — login & signup pages (Instagram card look), JWT stored in
  `localStorage`, session restored on reload, protected routes
- **Home** — left sidebar nav, stories tray, a reels strip, the post feed
  (like / comment inline), and a right-rail suggestions panel
- **Profile** — avatar, stats (posts/followers/following), bio, follow/unfollow,
  edit-profile modal (name, bio, avatar upload), posts & reels grids
- **Reels** — vertical, scroll-snapping video feed with in-view autoplay
- **Explore** — grid of reels
- **Create** — modal to upload posts, stories, and reels (drag & drop)
- **Search** — jump to a profile by exact username
- Responsive: full sidebar → icon rail → mobile bottom tab bar

## Project structure

```
frontend/
├── index.html
├── vite.config.js          # dev proxy: /api -> http://127.0.0.1:8000
├── public/instagram.svg
└── src/
    ├── main.jsx            # entry (Router + AuthProvider)
    ├── App.jsx             # routes
    ├── index.css           # theme variables + globals
    ├── utils.js            # timeAgo, avatar colors, count formatting
    ├── api/                # axios client + auth/users/posts/stories/reels
    ├── context/AuthContext.jsx
    ├── components/         # Sidebar, Layout, Post, StoriesTray, Suggestions,
    │                       # CreateModal, EditProfileModal, SearchPanel, Avatar…
    └── pages/             # Login, Signup, Home, Profile, Reels, Explore, Placeholder
```

## Setup

```bash
cd frontend
npm install
cp .env.example .env       # optional; defaults to the Vite proxy
npm run dev                # http://localhost:5173
```

Make sure the backend is running on `http://127.0.0.1:8000` (see
`../backend/README.md`). In dev, Vite proxies `/api` to it, so no CORS setup is
needed. For a different backend URL, set `VITE_API_URL` in `.env`.

### Build for production

```bash
npm run build      # outputs to dist/
npm run preview    # serve the production build locally
```

When deploying separately from the API, set `VITE_API_URL` to the full API base
(e.g. `https://api.example.com/api/v1`) and ensure the backend's
`BACKEND_CORS_ORIGINS` allows the frontend origin.

## Notes

- This is an original UI built to resemble Instagram's layout; it uses a text
  wordmark (Grand Hotel font) and outline icons rather than Instagram's
  proprietary assets.
- Some sidebar destinations (Messages, Notifications) are placeholders, since the
  backend doesn't implement those yet.
