# Flaws & Fixes

## Critical

- **Sync DB on async loop** (`db/engine.py:8`): driver is `psycopg2`; every query blocks the event loop. Unused asyncpg URI (`sqlalchemy_uri_v2`) hints at an unfinished async engine.
- **Inconsistent threshold** (`routers/notes.py:53,117`): `create` rejects near-duplicates at the threshold, but `search` ignores it — notes you can't create still appear in results.

## Performance

- **No ANN index on embeddings** (`migrations/versions/a7c3e9d2f481_*`): semantic and hybrid search do exact pgvector scans. Fine at notes scale; add HNSW (with iterative scans for the `user_id` filter) if note counts grow large.

## Security

- **No rate limiting** on `/auth/login`, `/signup` — brute-force risk.
- **Username enumeration** via distinct 409 on signup.
- **No password policy** — empty/trivial passwords allowed.

## Hygiene

- **First-admin lockout risk** — no seed/bootstrap path for the admin role.
- **Deploy**: Dockerfile runs `uv sync --locked` with no dev flag — packaging drift risk.

## Notes (not bugs)

- Auth is one opaque DB-backed token per login — costs one token + one user query per request.
- `Note.user_id` nullable vs `Feedback.user_id` non-null — inconsistent but likely intentional.
