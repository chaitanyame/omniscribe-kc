# OmniScribe v2 — Agent Task Breakdown (BFF-first)

This file converts [plan.md](plan.md) + [spec.md](spec.md) into small, checkable implementation tickets.

## Conventions

- **BFF-first**: every user feature must be reachable via the FastAPI API (no client→DB access).
- **Auth**: all protected endpoints require `Authorization: Bearer <access_token>`.
- **Isolation**: every DB query is scoped by `user_id = JWT.sub` (no DB RLS).
- **Error envelope**: all errors follow the standard shape in [spec.md](spec.md).
- **Polling**: UI polls every 5s (no realtime required in v1).

## Suggested Repo Layout (implementation target)

If you haven’t scaffolded yet, these tickets assume:

- `backend/` — FastAPI app + SQLAlchemy + Alembic
- `worker/` — worker container (can share code with backend via a package)
- `frontend/` — Next.js app
- `docker/` — compose/traefik config

If you choose a different layout, keep the *interfaces* identical.

---

## Epic A — Local stack (Docker + Traefik)

### A1. Docker Compose stack + Traefik routing
**Depends on**: none

**Do**
- Add `docker-compose.yml` + Traefik dynamic config for hostnames:
  - `omniscribe.localhost` (frontend)
  - `api.omniscribe.localhost` (FastAPI)
  - `auth.omniscribe.localhost` (GoTrue)
- Add healthchecks for each service.

**Key files**
- `docker-compose.yml`
- `docker/traefik/traefik.yml` (or equivalent)
- `docker/traefik/dynamic.yml`

**Done checks**
- `docker compose up` brings all services healthy within 60s.
- Each hostname routes correctly.

### A2. Environment variables + docs
**Depends on**: A1

**Do**
- Add `.env.example` covering all variables (DB, GoTrue URLs, R2, OpenRouter, Whisper).

**Key files**
- `.env.example`

**Done checks**
- Fresh clone can boot with `.env` filled.

### A3. Postgres extensions + roles
**Depends on**: A1

**Do**
- Ensure `pgcrypto` (or uuid extension) enabled.
- Decide migration role vs runtime role and encode in compose.

**Done checks**
- Database accepts connections from backend.

### A4. GoTrue config (self-hosted)
**Depends on**: A1, A3

**Do**
- Configure email confirmations OFF, JWT 60m, refresh tokens ON.
- Configure Google OAuth redirect allowlist for `http://omniscribe.localhost/*`.
- Verify:
  - `GET http://auth.omniscribe.localhost/auth/v1/user`
  - `GET http://auth.omniscribe.localhost/auth/v1/.well-known/jwks.json`

**Done checks**
- Signup + login works in dev.

### A5. Faster-Whisper service wired
**Depends on**: A1

**Do**
- Bring up whisper container and document model choice.

**Done checks**
- Whisper health endpoint responds.

### A6. R2 (or S3-compatible) connectivity
**Depends on**: A1

**Do**
- Add credentials/env; verify a test presign + PUT works.

**Done checks**
- Backend can generate presigned PUT URLs.

---

## Epic B — Backend skeleton (FastAPI) + DB migrations

### B1. Backend scaffold (FastAPI app)
**Depends on**: A1

**Do**
- Create FastAPI app with:
  - health endpoint `GET /health`
  - global error handler producing the standard envelope
  - OpenAPI enabled

**Key files**
- `backend/app/main.py`
- `backend/app/errors.py`

**Done checks**
- `GET http://api.omniscribe.localhost/health` returns 200.
- Validation errors return the standard envelope.

### B2. SQLAlchemy models + session management
**Depends on**: B1, A3

**Do**
- Add DB session dependency + base model.

**Key files**
- `backend/app/db/session.py`
- `backend/app/db/base.py`

**Done checks**
- A trivial endpoint can run a simple query.

### B3. Alembic initialized
**Depends on**: B2

**Do**
- Initialize Alembic; configure env for the compose DB.

**Key files**
- `backend/alembic.ini`
- `backend/alembic/env.py`

**Done checks**
- `alembic upgrade head` runs (even if no migrations yet).

### B4. Migrations: enums + core tables
**Depends on**: B3

**Do**
- Implement migrations exactly matching the SQL in [spec.md](spec.md):
  - enums: `recording_status`, `transcription_status`, `insight_status`, `job_process`, `job_status`, `theme_preference`
  - tables: `templates`, `recordings`, `transcriptions` (+ tsvector + GIN), `insights`, `job_queue`, `user_preferences`, `idempotency_keys`

**Done checks**
- `alembic upgrade head` creates all objects.

### B5. Seed templates
**Depends on**: B4

**Do**
- Seed system templates: meeting/interview/classroom/brainstorm/general.

**Done checks**
- `GET /templates` returns seeded templates in sorted order.

---

## Epic C — AuthN/AuthZ in the BFF

### C1. Auth dependency: remote-first token verification
**Depends on**: B1, A4

**Do**
- Implement FastAPI dependency:
  - Primary: call GoTrue `/auth/v1/user`
  - Fallback: verify JWT locally via JWKS
  - Extract `user_id` from JWT `sub`

**Key files**
- `backend/app/auth/deps.py`
- `backend/app/auth/jwks.py`

**Done checks**
- Unauthenticated requests to protected endpoints return 401 `UNAUTHENTICATED`.
- Valid token produces `user_id`.

### C2. Authorization guardrails
**Depends on**: C1, B4

**Do**
- Create helper patterns ensuring all ORM queries are scoped by authenticated `user_id`.

**Done checks**
- Add at least one integration test proving user A cannot read user B’s recording.

---

## Epic D — BFF contract fundamentals

### D1. Standard envelopes + pagination helpers
**Depends on**: B1

**Do**
- Implement:
  - standard success shapes for list endpoints: `{ items: [], next_cursor }`
  - standard error envelope

**Done checks**
- All list endpoints added later reuse a shared paginator.

### D2. Idempotency middleware/util
**Depends on**: B4, C1

**Do**
- Implement `Idempotency-Key` support:
  - store `(user_id, idempotency_key, method, path, request_hash, response_status, response_body)`
  - replay returns exact stored response
  - same key + different hash => 409 `CONFLICT`

**Key files**
- `backend/app/idempotency/service.py`

**Done checks**
- Tests for replay + conflict on key reuse.

---

## Epic E — Recordings API (core resource)

### E1. `POST /recordings` (metadata create)
**Depends on**: B4, C1, D2

**Done checks**
- Creates a recording in `recording` status.
- Uses idempotency.

### E2. `GET /recordings` (list + filters + search params)
**Depends on**: B4, C1, D1

**Do**
- Implement query params from spec:
  - `status`, `template_code`, `pinned`, `include_deleted`, `q`, `limit`, `cursor`

**Done checks**
- Cursor pagination stable.
- Deleted excluded by default.

### E3. `GET /recordings/:id` (detail)
**Depends on**: E2

**Done checks**
- Returns 404 for not-owned resources.

### E4. `PATCH /recordings/:id` (title/template)
**Depends on**: E3

### E5. Pin/unpin endpoints
**Depends on**: E3

### E6. Soft delete + restore endpoints
**Depends on**: E3

**Do**
- Soft delete sets `is_deleted/deleted_at`.
- Restore allowed within 7 days.

**Done checks**
- Attempting restore after window returns 409 `CONFLICT`.

---

## Epic F — Multipart upload (direct-to-R2)

### F1. `POST /uploads/multipart` (init)
**Depends on**: B4, C1, D2, E1, A6

**Do**
- Validate:
  - formats (WebM/MP3/WAV/M4A/OGG/FLAC)
  - max 500MB
- Create recording in `uploading` status.
- Return upload_id/object_key/part_size/presigned parts.

### F2. `POST /uploads/multipart/:upload_id/parts` (presign)
**Depends on**: F1

### F3. `POST /uploads/multipart/:upload_id/complete`
**Depends on**: F1

**Do**
- Persist `file_key/file_size/mime_type`, set `status=uploaded`.

### F4. `POST /uploads/multipart/:upload_id/abort`
**Depends on**: F1

---

## Epic G — Job queue + worker

### G1. Job service (atomic claim)
**Depends on**: B4

**Do**
- Implement atomic claim with `SELECT ... FOR UPDATE SKIP LOCKED`.

### G2. Job endpoints
**Depends on**: G1, C1

**Do**
- `GET /jobs` with cursor pagination.
- `POST /jobs/:id/cancel` with v1 semantics.

### G3. Start-job endpoints
**Depends on**: G1, D2, E3

**Do**
- `POST /recordings/:id/transcribe`
- `POST /recordings/:id/insights`
- Enforce “no duplicate active jobs for (recording_id, job_type)”.

### G4. Worker container scaffold
**Depends on**: A1, G1

**Do**
- Separate container that polls every 5s.
- Graceful shutdown.

### G5. Heartbeat + stale recovery policy
**Depends on**: G4

---

## Epic H — Transcription

### H1. Whisper integration service
**Depends on**: A5

### H2. Transcription job processor
**Depends on**: H1, G4, F3

**Do**
- Download audio from storage.
- Send to Whisper.
- Store transcript + segments + update tsvector.

### H3. Transcript endpoints
**Depends on**: H2

**Do**
- `GET /recordings/:id/transcript`

---

## Epic I — Insights

### I1. OpenRouter client + retry/backoff
**Depends on**: A2

### I2. Insight job processor
**Depends on**: I1, G4, H2

### I3. Insights endpoints
**Depends on**: I2

**Do**
- `GET /recordings/:id/insights`

---

## Epic J — Search, export, retention, cleanup

### J1. Full-text search via `q`
**Depends on**: H2, E2

### J2. Export endpoint
**Depends on**: H2, I2

**Do**
- `POST /recordings/:id/export` supports TXT/PDF/Markdown/JSON.
- Export works even if audio is already purged.

### J3. Soft-delete cleanup job (7 days)
**Depends on**: G4, E6

### J4. Audio retention purge job (30 days)
**Depends on**: G4, F3

---

## Epic K — Settings (BFF-compatible)

### K1. Settings API
**Depends on**: B4, C1

**Do**
- Add endpoints (shape can be finalized by implementation, but must support):
  - get/update profile fields
  - default template
  - transcription language
  - theme (light/dark/system)
  - auto-generate insights

### K2. Delete account flow (server-coordinated)
**Depends on**: K1

---

## Epic L — Frontend (wireframe-aligned)

These are UI tasks aligned with the HTML wireframes in `wireframes/`.

### L1. Next.js scaffold + auth wiring
**Depends on**: A1, A4

### L2. Landing page
**Depends on**: L1

### L3. Login + signup pages
**Depends on**: L1

### L4. Dashboard layout + sidebar
**Depends on**: L1

**Done checks**
- Sidebar contains All Recordings, template categories, pinned, settings.

### L5. Recordings list + filters/sort/search
**Depends on**: E2, L4

### L6. Recording flow pages (before/during/after)
**Depends on**: L4, F1

**Done checks**
- Primary CTA label matches wireframe: “Upload & Process”.

### L7. Recording detail page (tabs)
**Depends on**: E3, H3, I3

**Done checks**
- Transcript/Insights tabs.
- Export dropdown: PDF/Markdown/JSON/TXT.

### L8. Settings page
**Depends on**: K1

---

## Epic M — Testing (implementation-grade)

### M1. Contract test harness
**Depends on**: D1

**Do**
- Add a test suite enforcing:
  - error envelope
  - pagination shape

### M2. Authorization matrix tests
**Depends on**: C2, E1

### M3. Idempotency tests
**Depends on**: D2

### M4. Multipart upload tests
**Depends on**: F1

### M5. Job state machine tests
**Depends on**: G1

### M6. Multi-client smoke tests
**Depends on**: C1

**Do**
- Minimal scripted calls using bearer token (no cookies).

---

## Quick “Gap” checklist (must be covered somewhere)

- Wireframes: dashboard filters/sort, transcript/insights tabs, export formats, settings preferences.
- Policies: audio retention 30 days, soft delete restore 7 days, job cancel semantics.
- BFF: stable envelopes, bearer-token auth, cursor pagination, idempotency.
