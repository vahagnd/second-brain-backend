# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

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
