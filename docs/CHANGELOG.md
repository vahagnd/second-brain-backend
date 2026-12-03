# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

  - Hybrid keyword + semantic note search, now the default for `GET /notes`
    <details>
    Detailed description: `GET /notes` accepts `search_type=hybrid|semantic|like`, and `hybrid` is the new default (it was `semantic`). Hybrid search runs two retrievers in one Postgres query: keyword (English full-text `websearch_to_tsquery`, or a literal case-insensitive substring, with substring hits ranked first) and semantic (pgvector cosine similarity ≥ `HYBRID_SEARCH_SEMANTIC_MIN_SCORE`, default 0.3). Each takes up to `HYBRID_SEARCH_CANDIDATES` (50) notes; they are fused with weighted Reciprocal Rank Fusion, `score = Σ weight / (HYBRID_SEARCH_RRF_K + rank)` (k 60, weights `HYBRID_SEARCH_KEYWORD_WEIGHT` / `HYBRID_SEARCH_SEMANTIC_WEIGHT`, both 1.0). Queries shorter than `HYBRID_SEARCH_MIN_SEMANTIC_CHARS` (4) skip the embedding and run keyword-only. Hybrid items return `score` (fused, only its order matters) and a new `matched_by` list (`"keyword"`, `"semantic"`). Results are sorted by score; `order_by` sets the direction and `sort_by` is ignored; `top_k` still applies to `semantic` only. Invalid `search_type` returns `422`. Fixes: `semantic` results are now really sorted by score (previously `order_by` had no effect), and `like` matches `%`, `_` and `\` literally instead of as wildcards. Clients that relied on the default being `semantic` must now pass `search_type=semantic`.
    </details>

  - **Breaking:** Embeddings moved to pgvector, with full-text indexes on notes
    <details>
    Detailed description: The `postgres` service now uses the `pgvector/pgvector:pg16` image (same PostgreSQL 16, so the existing data volume is reused). Migration `a7c3e9d2f481` enables the `vector` and `pg_trgm` extensions, converts `notes.embedding` from JSONB to `vector(384)` in place (existing embeddings are kept; NULLs stay NULL), adds the generated column `notes.content_tsv` (`to_tsvector('english', content)`) with a GIN index, and adds a trigram GIN index on `notes.content`. No ANN index is created: exact nearest-neighbour search is used, which has perfect recall at notes scale. Semantic search and duplicate detection on `POST /notes` now run in SQL instead of loading every note into Python, and list endpoints no longer load embeddings. The new `pgvector` Python dependency is added to `second-brain-db`. Upgrade: pull the new image (`docker compose pull postgres` or `docker compose up -d --build`), then run `alembic upgrade head`. Running against a Postgres without the `vector` extension available makes the migration fail. Downgrading converts embeddings back to JSONB.
    </details>

  - Embedding model is downloaded by a seed service and preloaded before the gateway serves traffic
    <details>
    Detailed description: A new one-shot `seed` service (`python seed.py`, same image as the gateway) runs after `migrations` and downloads the `EMBEDDING_MODEL` into a new shared `hf_cache` Docker volume mounted at `/hf_cache` (`HF_HOME=/hf_cache`). It exits non-zero if the download fails, which stops the gateway from starting. The gateway now depends on `seed` completing successfully (instead of `migrations`), mounts the same volume, and loads the model in a FastAPI lifespan handler, so uvicorn accepts requests only after the model is in memory and the first notes create/search request no longer blocks on a download. The model is downloaded once per volume; later restarts load it from disk. Side effects: gateway startup takes longer (first run includes the download), and if the model cannot be loaded the gateway fails to start and is restarted by `restart: unless-stopped`. Running outside compose: run `python seed.py` first, or let the gateway download the model at startup.
    </details>

  - **Breaking:** Replaced JWT + refresh token auth with a single DB-backed token
    <details>
    Detailed description: `POST /auth/login` now returns `{"access_token", "token_type": "bearer"}` without `refresh_token`. The token is an opaque random string, sent as `Authorization: Bearer <token>`; only its SHA-256 hash is stored in the new `auth_tokens` table with an `expires_at` of `AUTH_TOKEN_EXPIRE_DAYS` (default 30) days. Each login creates its own token, so several sessions can be active at once; expired tokens return `401 Unauthenticated` and are deleted when used or on the next successful login. `POST /auth/logout` deletes only the token used for the request. `PATCH /users/me/password` deletes all of the user's other tokens and keeps the current one; `PATCH /admin/users/{user_id}/password` now deletes all of that user's tokens. `POST /auth/refresh` is removed (`404`). The admin guard's `403` detail is now `Forbidden`. Migration `1eb46f6ce162` drops `refresh_tokens` and `revoked_access_tokens` and creates `auth_tokens`, so every existing session is invalidated and users must log in again. Upgrade: remove `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` and `JWT_REFRESH_TOKEN_EXPIRE_DAYS` from `.env`, optionally set `AUTH_TOKEN_EXPIRE_DAYS`, run `alembic upgrade head`, and drop the refresh flow in clients. The `python-jose` dependency is removed.
    </details>

  - Added authenticated user feedback endpoints
    <details>
    Detailed description: `POST /users/feedback` accepts `text`, requires bearer authentication, stores feedback with the current user's ID, and returns the created feedback with timestamps. `GET /admin/feedback` requires an admin bearer token and returns all feedback ordered by newest first with a total count. `DELETE /admin/feedback/{feedback_id}` requires an admin bearer token, deletes feedback by ID, returns `204 No Content` on success, and returns `404 Not Found` when the feedback item does not exist. Feedback is stored in a dedicated `feedback` table with `ON DELETE CASCADE` ownership through `users.id`.
    </details>

  - Added public signup and authenticated password change endpoints
    <details>
    Detailed description: `POST /auth/signup` accepts `username` and `password`, rejects duplicate usernames with `409 Conflict`, hashes the password, creates a regular `user` role account, and returns user details without a password hash. `PATCH /users/me/password` accepts `current_password` and `new_password`, requires bearer authentication, returns `401 Unauthorized` when the current password is invalid, hashes the new password, updates the authenticated user's password, revokes all refresh tokens for that user, and returns user details without a password hash.
    </details>

---

## [0.1.0] - 2026-05-03

> Changelog not maintained prior to this release.

---

[0.1.0]: https://github.com/vahagnd/second-brain-backend/releases/tag/v0.1.0
[Unreleased]: https://github.com/vahagnd/second-brain-backend/compare/v0.1.0...develop
