# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

  - Business logic moved from routers into service classes
    <details>
    Detailed description: Internal refactor with no API change: same routes, request and response bodies, status codes and error `detail` texts. New services in `second-brain-service`: `UserService` (create, get, list, delete, rename, own/admin password change with session revocation, role change with the own-role guard, `has_admin`), `SessionService` (login, logout, token authentication, with the token lifetime passed in from `AUTH_TOKEN_EXPIRE_DAYS`), `NoteService` (create with semantic duplicate check, list/search/sort/paginate as `NotePage`, get, delete, admin-sees-all scoping) and `FeedbackService`. Services raise domain errors from `second_brain_service.exceptions` (`NotFoundError`, `ConflictError`, `InvalidCredentialsError`, `UnauthenticatedError`, `DuplicateNoteError`), which the gateway maps to 404/409/401 in `utils/exception_handlers.py`; `UnauthenticatedError` keeps the `WWW-Authenticate: Bearer` header and `DuplicateNoteError` keeps the `similar_notes` body. Routers now only call a service and shape the response. Service providers live in `dependencies/services.py` (replacing `dependencies/embedding.py`). Embedding similarity ranking moved from `NoteRepository.search_by_embedding` (removed) into `NoteService`, and `sort_and_paginate` moved to `second_brain_service.utils.pagination`, so the package dependency is now `second-brain-service` → `second-brain-db` (previously the reverse). `second-brain-service` now declares `passlib[bcrypt]`/`bcrypt` itself. The seed's admin step uses `UserService`.
    </details>

  - Repositories share a generic `BaseRepository` with Pydantic input schemas
    <details>
    Detailed description: Internal refactor of `second-brain-db`, with no API change. New `repository/base.py` holds `BaseRepository[Model, CreateSchema, UpdateSchema]` with `add(schema)`, `get_all(**filters)`, `get_one_or_none(obj_id, **filters)`, `update(obj_id, schema, **filters)` and `delete(obj_id, **filters)`. Filters are equality conditions on columns, and a filter set to `None` is skipped (so `user_id=None` still means "all notes" for admins). New `second_brain_db/schemas.py` holds the write inputs: `NoteCreateSchema`, `FeedbackCreateSchema`, `UserCreateSchema`, `UserUpdateSchema` (fields left `None` are unchanged), `AuthTokenCreateSchema` and `EmptyUpdateSchema` for tables without updates. `UserRepository`, `NoteRepository`, `FeedbackRepository` and `AuthTokenRepository` now extend the base and keep only their own queries (`get_one_or_none_by_username`, `count_by_role`, `search_by_content`, `search_by_embedding`, token-hash lookups and bulk deletes). Removed: `UserRepository.update_password` / `update_role` (use `update` with `UserUpdateSchema`). The note methods' argument order changed from `(user_id, note_id)` to `(note_id, user_id=...)`. `pydantic` is now an explicit dependency of `second-brain-db`.
    </details>

  - Added admin endpoint to change a user's role
    <details>
    Detailed description: `PATCH /admin/users/{user_id}/role` (admin only) accepts `{"role": "user" | "admin"}` and returns the user's details. Several admins are allowed. When the role actually changes, all of the target user's auth tokens are deleted, so they must log in again; setting the current role is a no-op that keeps their sessions. Error cases: `409 Cannot change your own role` when the target is the calling admin (this guarantees at least one admin always remains), `404 User not found`, `422` for any other role value, `401`/`403` for missing auth or a non-admin caller. **Behavior change:** `POST /admin/users` now also validates `role` against `user` / `admin` and returns `422` for anything else (it previously stored any string). Adds `UserRepository.update_role()`. The API analytics statistics were recounted (they had drifted from the endpoint list).
    </details>

  - Seed service creates the initial admin on a fresh database
    <details>
    Detailed description: `seed.py` gains an `ensure_initial_admin()` step that runs before the embedding model download. Inputs: `ADMIN_USERNAME` and `ADMIN_PASSWORD` (new `AdminBootstrapSettings`, `ADMIN_` prefix, passed to the `seed` service in compose, which now also receives the `POSTGRES_*` variables). If any user with role `admin` exists, the step does nothing, so it is idempotent and the variables may stay empty on existing deployments. Otherwise it creates a user with role `admin` and a bcrypt-hashed password. Error cases: the seed exits non-zero, and the gateway does not start, when no admin exists and the variables are missing or empty, or when `ADMIN_USERNAME` already belongs to a non-admin user. Side effects: changing `ADMIN_PASSWORD` after the admin exists has no effect. Adds `UserRepository.count_by_role()`. Outside compose, run `python seed.py` with the variables set.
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
