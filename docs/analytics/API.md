# Gateway API Analytics

**Base path:** `/api/v1`
**Total endpoints:** 21

---

## Startup

Compose start order: `postgres` (healthy) → `migrations` → `seed` → `gateway`.

- **`seed`** (`python seed.py`): one-shot; downloads `EMBEDDING_MODEL` into the Hugging Face cache and
  exits non-zero on failure, which blocks the gateway from starting.
- **`gateway`**: loads the embedding model in its FastAPI lifespan handler; no requests are served until
  the model is in memory.
- **`hf_cache` volume**: shared by `seed` and `gateway` at `/hf_cache` (`HF_HOME=/hf_cache`), so the model
  is downloaded once per volume and later starts load it from disk.

| Variable | Default | Used by | Purpose |
|----------|---------|---------|---------|
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | seed, gateway | sentence-transformers model name |
| `HF_HOME` | `/hf_cache` (set in compose) | seed, gateway | Hugging Face cache directory |

Outside compose, run `python seed.py` before the gateway, or let the gateway download the model at startup.

**Database:** `postgres` uses the `pgvector/pgvector:pg16` image. Migrations enable the `vector` and `pg_trgm`
extensions; `notes.embedding` is `vector(384)` (cosine distance computed in SQL), and `notes.content_tsv` is a
generated English full-text column with a GIN index. A trigram GIN index on `notes.content` backs substring search.

---

## Summary Table

| # | Method | Path | Tag | Auth Required | Admin Only | Success Code |
|---|--------|------|-----|:---:|:---:|:---:|
| 1 | GET | `/health` | health | No | No | 200 |
| 2 | GET | `/version` | system | No | No | 200 |
| 3 | POST | `/auth/signup` | auth | No | No | 201 |
| 4 | POST | `/auth/login` | auth | No | No | 200 |
| 5 | POST | `/auth/logout` | auth | Yes | No | 200 |
| 6 | GET | `/users/me` | users | Yes | No | 200 |
| 7 | PATCH | `/users/me` | users | Yes | No | 200 |
| 8 | PATCH | `/users/me/password` | users | Yes | No | 200 |
| 9 | POST | `/users/feedback` | users | Yes | No | 201 |
| 10 | GET | `/notes` | notes | Yes | No | 200 |
| 11 | POST | `/notes` | notes | Yes | No | 201 |
| 12 | GET | `/notes/{note_id}` | notes | Yes | No | 200 |
| 13 | DELETE | `/notes/{note_id}` | notes | Yes | No | 204 |
| 14 | POST | `/admin/users` | admin | Yes | Yes | 201 |
| 15 | GET | `/admin/feedback` | admin | Yes | Yes | 200 |
| 16 | DELETE | `/admin/feedback/{feedback_id}` | admin | Yes | Yes | 204 |
| 17 | GET | `/admin/users` | admin | Yes | Yes | 200 |
| 18 | GET | `/admin/users/{user_id}` | admin | Yes | Yes | 200 |
| 19 | DELETE | `/admin/users/{user_id}` | admin | Yes | Yes | 204 |
| 20 | PATCH | `/admin/users/{user_id}` | admin | Yes | Yes | 200 |
| 21 | PATCH | `/admin/users/{user_id}/password` | admin | Yes | Yes | 200 |

---

## Endpoints by Tag

---

### Health

#### `GET /health`

- **Description:** Health check endpoint.
- **Auth:** None
- **Response 200:**
  ```json
  { "status": "ok" }
  ```

---

### System

#### `GET /version`

- **Description:** Get the application version.
- **Auth:** None
- **Response 200:**
  ```json
  { "version": "string" }
  ```

---

### Auth

#### `POST /auth/signup`

- **Description:** Create a regular user account.
- **Auth:** None
- **Request Body:**
  ```json
  {
    "username": "string",
    "password": "string"
  }
  ```
- **Response 201:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "user"
  }
  ```
- **Response 409:** Username already exists

---

#### `POST /auth/login`

- **Description:** Authenticate a user and return a new opaque auth token. Each login creates its own token, so several sessions can be active at once. The token is valid for `AUTH_TOKEN_EXPIRE_DAYS` days (default 30); only its SHA-256 hash is stored. Expired tokens are cleaned up on every successful login.
- **Auth:** None
- **Request Body:**
  ```json
  {
    "username": "string",
    "password": "string"
  }
  ```
- **Response 200:**
  ```json
  {
    "access_token": "string",
    "token_type": "bearer"
  }
  ```
- **Response 401:** Invalid credentials

---

#### `POST /auth/logout`

- **Description:** Delete the auth token used for this request. Other sessions of the user stay logged in.
- **Auth:** Bearer token
- **Response 200:**
  ```json
  { "message": "Logged out successfully" }
  ```
- **Response 401:** Unauthenticated

---

### Users

#### `GET /users/me`

- **Description:** Get the current authenticated user's details.
- **Auth:** Bearer token
- **Response 200:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "string"
  }
  ```
- **Response 401:** Unauthenticated

---

#### `PATCH /users/me`

- **Description:** Update the current authenticated user's username.
- **Auth:** Bearer token
- **Request Body:**
  ```json
  { "new_username": "string | null" }
  ```
- **Response 200:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "string"
  }
  ```
- **Response 401:** Unauthenticated
- **Response 409:** Username already taken

---

#### `PATCH /users/me/password`

- **Description:** Update the current authenticated user's password and delete all of the user's other auth tokens. The token used for this request stays valid.
- **Auth:** Bearer token
- **Request Body:**
  ```json
  {
    "current_password": "string",
    "new_password": "string"
  }
  ```
- **Response 200:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "string"
  }
  ```
- **Response 401:** Unauthenticated or invalid current password

---

#### `POST /users/feedback`

- **Description:** Create feedback for the current authenticated user.
- **Auth:** Bearer token
- **Request Body:**
  ```json
  { "text": "string" }
  ```
- **Response 201:**
  ```json
  {
    "id": 1,
    "text": "string",
    "created_at": "2026-05-09T00:00:00Z",
    "updated_at": "2026-05-09T00:00:00Z",
    "user_id": 1
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - insufficient permissions
- **Response 422:** Validation error

---

### Notes

#### `GET /notes`

- **Description:** List notes with sorting and pagination. Supports hybrid (default), semantic and LIKE search. Admins see all notes; regular users see only their own.
- **Auth:** Bearer token
- **Query Parameters:**

  | Parameter | Type | Default | Description |
  |-----------|------|---------|-------------|
  | `search` | string or null | null | Search query string |
  | `search_type` | "hybrid", "semantic" or "like" | "hybrid" | Search mode (see below) |
  | `top_k` | int (> 0) | 5 | Max results for semantic search only |
  | `sort_by` | "id", "content", "created_at", "updated_at" | "id" | Sort field; ignored by hybrid and semantic search, which sort by `score` |
  | `order_by` | "asc" or "desc" | "desc" | Sort direction (also applies to `score`) |
  | `page` | int (> 0) | 1 | Page number (1-based) |
  | `limit` | int (> 0) | 10 | Items per page |

- **Search modes:**
  - **`hybrid`** (default): runs a keyword retriever and a semantic retriever in Postgres and fuses them with weighted Reciprocal Rank Fusion: `score = Σ weight / (HYBRID_SEARCH_RRF_K + rank)`.
    - Keyword: full-text match (`websearch_to_tsquery('english', …)`, so quoted phrases and `-exclusions` work) or a literal case-insensitive substring match. Substring hits rank first.
    - Semantic: pgvector cosine nearest neighbours with similarity ≥ `HYBRID_SEARCH_SEMANTIC_MIN_SCORE`.
    - Each retriever contributes up to `HYBRID_SEARCH_CANDIDATES` notes. Queries shorter than `HYBRID_SEARCH_MIN_SEMANTIC_CHARS` (after trimming) skip the embedding and run keyword-only.
    - Each item carries `score` (fused RRF score; only the order matters) and `matched_by` (`"keyword"`, `"semantic"` or both).
  - **`semantic`**: pgvector cosine similarity, top `top_k` notes, `score` is the cosine similarity.
  - **`like`**: literal case-insensitive substring match (`%`, `_` and `\` are matched literally), no score. Use it for strict "contains exactly" lookups.

- **Settings:**

  | Variable | Default | Purpose |
  |----------|---------|---------|
  | `HYBRID_SEARCH_CANDIDATES` | 50 | Candidates taken from each retriever before fusion |
  | `HYBRID_SEARCH_RRF_K` | 60 | RRF rank constant |
  | `HYBRID_SEARCH_KEYWORD_WEIGHT` | 1.0 | RRF weight of the keyword list |
  | `HYBRID_SEARCH_SEMANTIC_WEIGHT` | 1.0 | RRF weight of the semantic list |
  | `HYBRID_SEARCH_MIN_SEMANTIC_CHARS` | 4 | Shorter queries run keyword-only |
  | `HYBRID_SEARCH_SEMANTIC_MIN_SCORE` | 0.3 | Minimum cosine similarity for a semantic candidate |

- **Response 200:**
  ```json
  {
    "total": 42,
    "search_type": "hybrid | semantic | like | null",
    "page": 1,
    "limit": 10,
    "pages": 5,
    "items": [
      {
        "id": 1,
        "content": "string",
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
        "user_id": 1,
        "score": 0.0328,
        "matched_by": ["keyword", "semantic"]
      }
    ]
  }
  ```
  > `score` is present for `hybrid` and `semantic`; `matched_by` only for `hybrid`.

- **Response 422:** Invalid `search_type` or other query parameter

- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - insufficient permissions

---

#### `POST /notes`

- **Description:** Create a new note. Checks for semantic duplicates before saving (pgvector cosine similarity ≥ `SIMILARITY_SEARCH_THRESHOLD`, up to `SIMILARITY_SEARCH_TOP_K` matches).
- **Auth:** Bearer token
- **Request Body:**
  ```json
  { "content": "string" }
  ```
- **Response 201:**
  ```json
  {
    "id": 1,
    "content": "string",
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z",
    "user_id": 1
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - insufficient permissions
- **Response 409:** A similar note already exists
  ```json
  {
    "message": "One or more similar notes already exist",
    "similar_notes": [
      {
        "id": 1,
        "content": "string",
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
        "user_id": 1,
        "score": 0.97
      }
    ]
  }
  ```

---

#### `GET /notes/{note_id}`

- **Description:** Get a single note by its ID. Admins can access any note; regular users can only access their own.
- **Auth:** Bearer token
- **Path Parameters:**

  | Parameter | Type | Description |
  |-----------|------|-------------|
  | `note_id` | int | Note ID |

- **Response 200:**
  ```json
  {
    "id": 1,
    "content": "string",
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z",
    "user_id": 1
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - insufficient permissions
- **Response 404:** Note not found

---

#### `DELETE /notes/{note_id}`

- **Description:** Delete a note by its ID. Admins can delete any note; regular users can only delete their own.
- **Auth:** Bearer token
- **Path Parameters:**

  | Parameter | Type | Description |
  |-----------|------|-------------|
  | `note_id` | int | Note ID |

- **Response 204:** No content
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - insufficient permissions
- **Response 404:** Note not found

---

### Admin

> All admin endpoints require an authenticated user with the `admin` role.

#### `POST /admin/users`

- **Description:** Create a new user.
- **Auth:** Bearer token - admin role required
- **Request Body:**
  ```json
  {
    "username": "string",
    "password": "string",
    "role": "user"
  }
  ```
- **Response 201:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "string"
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required
- **Response 409:** Username already exists

---

#### `GET /admin/feedback`

- **Description:** List all submitted feedback.
- **Auth:** Bearer token - admin role required
- **Response 200:**
  ```json
  {
    "total": 1,
    "items": [
      {
        "id": 1,
        "text": "string",
        "created_at": "2026-05-09T00:00:00Z",
        "updated_at": "2026-05-09T00:00:00Z",
        "user_id": 1
      }
    ]
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required

---

#### `DELETE /admin/feedback/{feedback_id}`

- **Description:** Delete feedback by ID.
- **Auth:** Bearer token - admin role required
- **Path Parameters:**

  | Parameter | Type | Description |
  |-----------|------|-------------|
  | `feedback_id` | int | Feedback ID |

- **Response 204:** No content
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required
- **Response 404:** Feedback not found

---

#### `GET /admin/users`

- **Description:** List all users.
- **Auth:** Bearer token - admin role required
- **Response 200:**
  ```json
  {
    "total": 5,
    "items": [
      {
        "id": 1,
        "username": "string",
        "role": "string"
      }
    ]
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required

---

#### `GET /admin/users/{user_id}`

- **Description:** Get a user by ID.
- **Auth:** Bearer token - admin role required
- **Path Parameters:**

  | Parameter | Type | Description |
  |-----------|------|-------------|
  | `user_id` | int | User ID |

- **Response 200:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "string"
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required
- **Response 404:** User not found

---

#### `DELETE /admin/users/{user_id}`

- **Description:** Delete a user by ID.
- **Auth:** Bearer token - admin role required
- **Path Parameters:**

  | Parameter | Type | Description |
  |-----------|------|-------------|
  | `user_id` | int | User ID |

- **Response 204:** No content
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required
- **Response 404:** User not found

---

#### `PATCH /admin/users/{user_id}`

- **Description:** Update a user's username.
- **Auth:** Bearer token - admin role required
- **Path Parameters:**

  | Parameter | Type | Description |
  |-----------|------|-------------|
  | `user_id` | int | User ID |

- **Request Body:**
  ```json
  { "new_username": "string | null" }
  ```
- **Response 200:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "string"
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required
- **Response 404:** User not found
- **Response 409:** Username already taken

---

#### `PATCH /admin/users/{user_id}/password`

- **Description:** Update a user's password and delete all of that user's auth tokens, logging out every session.
- **Auth:** Bearer token - admin role required
- **Path Parameters:**

  | Parameter | Type | Description |
  |-----------|------|-------------|
  | `user_id` | int | User ID |

- **Request Body:**
  ```json
  { "new_password": "string" }
  ```
- **Response 200:**
  ```json
  {
    "id": 1,
    "username": "string",
    "role": "string"
  }
  ```
- **Response 401:** Unauthenticated
- **Response 403:** Forbidden - admin role required
- **Response 404:** User not found

---

## Statistics

### Endpoint Count by Tag

| Tag | Count |
|-----|------:|
| health | 1 |
| system | 1 |
| auth | 4 |
| users | 4 |
| notes | 4 |
| admin | 8 |
| **Total** | **22** |

### HTTP Method Distribution

| Method | Count |
|--------|------:|
| GET | 9 |
| POST | 6 |
| PATCH | 4 |
| DELETE | 3 |
| **Total** | **22** |

### Auth Requirements

| Category | Count |
|----------|------:|
| No auth required | 5 |
| Auth required (any role) | 9 |
| Auth required (admin only) | 8 |
| **Total** | **22** |

### Status Code Usage

| Status Code | Meaning | Endpoint Count |
|-------------|---------|:--------------:|
| 200 | OK | 15 |
| 201 | Created | 4 |
| 204 | No Content | 3 |
| 401 | Unauthorized | 19 |
| 403 | Forbidden | 13 |
| 404 | Not Found | 7 |
| 409 | Conflict | 5 |
