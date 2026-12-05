# Second Brain - Future Plans

## Future Phase

Only after system is stable:

### Phase: Knowledge Structuring

- Tags for notes
- Categories or collections
- Basic relationships between notes
- Metadata (source, type, priority)

---

### Phase: Intelligence Layer

- AI-assisted note querying
- RAG-style architecture

---

## Infrastructure

Not needed yet. Add each piece only when a feature needs it.

### Background jobs (workers)

- Needed for: LLM auto-tagging on note create, bulk note import through the API.
- Not for: the duplicate check on create (the user waits for the 409), LLM querying (stream the answer instead).
- Re-embedding all notes (model change, `note_chunks` #4) is a one-shot job like `seed`, not a worker.
- Order: FastAPI `BackgroundTasks` → Postgres queue (procrastinate or `FOR UPDATE SKIP LOCKED`) → broker.
- A worker that embeds loads its own copy of the model.

### Scheduled cleanup

- Not needed yet: expired auth tokens are deleted on login and when used.
- Needed once these exist: finished queue jobs, login-attempt / rate-limit rows, trashed notes, LLM usage records.
- Start with a background task in the gateway `lifespan`, every few hours.
- Later: `cleanup.py` as its own compose service, like `seed.py`.

### Redis

- Not needed yet: tokens live in Postgres, the model is cached in-process, one uvicorn process.
- Daily feedback limit (#44): count rows in Postgres.
- Needed when several gateway processes must share rate-limit counters, or if a Redis queue (arq, RQ, Celery) is chosen.

### Message brokers

- Keep the queue in Postgres while possible: a note and its job save in one transaction.
- RabbitMQ: when the backend splits into services that pass jobs to each other, or needs routing, priorities or delayed retries.
- Kafka: not a fit; it suits many independent consumers re-reading high-volume event streams.

### Monitoring

- Error tracking (Sentry / GlitchTip) once hosted for other users (#38).
- LLM usage and cost per user in a Postgres table, to allow per-user caps.

### Disk housekeeping

- Log rotation in `docker-compose.yml` (`max-size`, `max-file`).
- Prune old gateway images on deploy.
- Remove old models from `hf_cache` after changing `EMBEDDING_MODEL`.
- One-off: check for notes with `user_id IS NULL`.

---
