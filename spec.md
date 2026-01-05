# OmniScribe v2 Core Specification

## Overview

OmniScribe  is a privacy-focused voice recording application with AI transcription and insights. Users record or upload audio directly in the browser, transcribe using self-hosted Faster-Whisper, and generate template-based AI insights using OpenRouter API. User data is isolated via strict, server-side authorization checks (every query scoped to the authenticated user).

## v1 Scope (Locked)

v1 ships the following user-facing features:

- Landing page
- Sign up + sign in (email/password + Google)
- Settings page
- System templates
- Recording + upload
- Recording detail (transcript + insights)
- Transcription
- AI insights
- Search
- Export

v1 policy decisions:

- **Audio retention**: keep uploaded audio files for **30 days**, then automatically purge the audio from storage.
- Transcripts + insights remain available after audio purge.

## Architecture Decision (v2)

OmniScribe v2 uses:

- **Self-hosted Supabase Auth (GoTrue)** for authentication (email/password + Google OAuth) and JWT issuance.
- **Self-hosted PostgreSQL** as the primary database.
- A **custom backend (FastAPI)** for the application API (recordings, uploads, jobs, transcription, insights, export).
- A **custom worker service** for background processing (transcription + insight generation).

Supabase Edge Functions and Supabase Storage are **not required** for v2 core unless explicitly added later.

### Auth Verification Strategy

For protected API routes, OmniScribe uses:

- **Primary**: remote verification by calling the **self-hosted GoTrue** service to resolve the current user from the access token.
- **Fallback**: local JWT verification using the **GoTrue JWKS** endpoint when remote verification is unavailable.

Auth settings (v2 decisions):

- Email confirmations: **OFF**
- Access token (JWT) lifetime: **60 minutes**
- Refresh tokens: **ON**

Endpoints (self-hosted GoTrue behind Traefik in local dev):

- Remote verification: `GET http://auth.omniscribe.localhost/auth/v1/user` with `Authorization: Bearer <access_token>`
- JWKS: `GET http://auth.omniscribe.localhost/auth/v1/.well-known/jwks.json`

Google OAuth (local dev): allow redirects under `http://omniscribe.localhost/*`.

## User Experience Flow

### Landing Page (Unauthenticated)
1. User visits the application landing page, where he can also see sign up and login.
2. User can view features, pricing, and benefits in the landing page.
3. User creates a new account or logs in to existing account, he can also use google sign on.

### Dashboard (Post-Login)
4. User lands on the dashboard displaying all recordings along with the status of recording.
5. The dashboard matches the wireframes:
  - Top bar: search, profile menu, **New Recording** CTA
  - Left navigation: **All Recordings** + template categories + pinned items + **Settings**
  - Main area: filters (Template, Status), sorting, recording cards grid

Note: audio files are retained for **30 days**; transcripts/insights remain beyond that.

### Recording & Transcription Workflow
6. User initiates new recording by:
   - Recording audio directly in the app, OR
   - Uploading an audio file
7. User names the recording and selects an appropriate template
8. User clicks "Upload & Process" (wireframe wording) to upload and start processing
9. Status updates refresh automatically via polling (every 5 seconds)
10. Transcription runs in the background; insights can be auto-generated based on user preferences
11. Transcript and insights are viewable on the recording detail page with tabs (Transcript / Insights)

### Management & Organization
12. User can perform actions on recordings:
    - Search across all recordings and transcripts
    - Pin important recordings for quick access
    - Organize recordings by template categories
    - Export recordings and insights in various formats
  - Delete recordings (soft delete; visible via Status filter)
13. Deleted recordings can be restored for 7 days before permanent removal

## User Stories

### Landing Page
- As a visitor, I want to see a landing page with features and benefits so that I understand the product value
- As a visitor, I want clear sign-up and login options so that I can access the application
- As a visitor, I want to view pricing information so that I understand costs before signing up

### Authentication
- As a new user, I want to sign up with email/password so that I can create an account
- As a user, I want to sign in with Google OAuth so that I can access my account quickly
- As a user, I want to reset my password via email so that I can recover my account

### Dashboard & Navigation
- As a user, I want to see all my recordings on the dashboard so that I have an overview of my content
- As a user, I want sidebar navigation so that I can quickly access different views
- As a user, I want to filter recordings by template type so that I can find specific categories
- As a user, I want to pin important recordings so that I can access them quickly
- As a user, I want a deleted recordings view/filter so that I can recover accidentally deleted items

### Recording
- As a user, I want to record audio directly in the browser so that I don't need external software
- As a user, I want to pause and resume recording so that I can take breaks
- As a user, I want to see a waveform visualization so that I know my audio is being captured
- As a user, I want auto-backup every 30 seconds so that I don't lose recordings if something fails

### Upload
- As a user, I want to upload audio files via drag-and-drop so that I can transcribe existing recordings
- As a user, I want resumable uploads so that large files don't fail on network issues
- As a user, I want to see upload progress so that I know how long it will take

### Transcription
- As a user, I want to initiate transcription manually so that I control when processing happens
- As a user, I want status updates to refresh automatically (polling) so that I know transcription progress
- As a user, I want to cancel transcription so that I can stop long-running jobs
- As a user, I want word-level timestamps so that I can navigate audio by text

### AI Insights
- As a user, I want to generate insights from my transcript so that I can extract key information
- As a user, I want to select a template so that insights match my recording type
- As a user, I want to see token usage so that I understand API costs

### Organization
- As a user, I want to title and organize recordings so that I can find them later
- As a user, I want to search across transcripts so that I can locate specific content
- As a user, I want soft delete with recovery so that I can undo accidental deletions

## Requirements

### Functional Requirements

#### FR1: Landing Page
1. Public landing page accessible without authentication
2. Hero section with product value proposition
3. Features section highlighting key capabilities
4. Pricing section with plan details (if applicable)
5. Call-to-action buttons for Sign Up and Login
6. Responsive design for mobile and desktop

#### FR2: Authentication
1. Users can register with email and password
2. Users can sign in with Google OAuth (optional)
3. JWT-based session management via Supabase GoTrue
4. Password reset via email with secure token
5. Session expiry with refresh token support
6. Redirect to dashboard after successful login

#### FR3: Dashboard & Navigation
1. Dashboard as default post-login view
2. Left sidebar with navigation sections:
   - All Recordings (default)
  - Template categories (Classroom, Meeting, Interview, Brainstorm, General)
  - Pinned
  - Settings
3. Recording list with title, date, template, status, duration
4. Quick actions (play, transcribe, pin, delete) on each recording
5. Search bar for filtering recordings
6. Responsive sidebar (collapsible on mobile)
7. Filter chips for Template and Status
8. Sorting options (newest/oldest/duration)

#### FR4: Audio Recording
1. Browser-based recording using MediaRecorder API
2. WebM/Opus codec for optimal quality and compression
3. Pause/resume functionality
4. Auto-backup to IndexedDB every 30 seconds
5. Real-time waveform visualization
6. Maximum recording duration: 2 hours
7. Recording state persisted across page refresh (via IndexedDB)

#### FR5: Audio Upload
1. Resumable uploads via multipart presigned URLs (S3-compatible, direct-to-R2)
2. Accepted formats: WebM, MP3, WAV, M4A, OGG, FLAC
3. Maximum file size: 500MB
4. Drag-and-drop support
5. Progress indication with percentage and ETA
6. Upload cancellation support

#### FR6: Transcription
1. Transcription is initiated by the user action "Upload & Process" (or equivalent processing start action)
2. Self-hosted Faster-Whisper engine
3. Automatic language detection
4. Word-level timestamps in output
5. Cancel/retry support for failed jobs
6. Status updates via polling (every 5 seconds)
7. Job status flow: pending → processing → completed (or failed, cancelled)
8. On cancellation, any partial transcription artifacts created during processing are deleted

#### FR7: AI Insights
1. User-initiated insight generation (after transcription)
2. Template-based extraction system
3. OpenRouter API with Claude 3.5 Sonnet model
4. Token usage tracking per insight
5. One insight per recording (stored as JSONB)
6. Retry support for failed generations

#### FR8: Pre-defined Templates (System-Defined)
1. **Meeting** - Extracts: summary, action items, key decisions, attendee mentions
2. **Interview** - Extracts: candidate info, strengths, concerns, questions answered
3. **Classroom** - Extracts: key concepts, main points, definitions, examples
4. **Brainstorm** - Extracts: ideas, themes, next steps, follow-ups
5. **General** - Extracts: summary, main topics, action items

#### FR9: Organization & Search
1. Title and metadata for recordings
2. PostgreSQL full-text search across transcripts
3. Pin/unpin recordings for quick access
4. Filter recordings by template category
5. Soft delete with 7-day recovery window
6. Deleted recordings view/filter for recoverable items
7. Permanent deletion after 7 days (automated cleanup)
8. Export recordings and insights (TXT, PDF, Markdown, JSON formats)

#### FR10: Retention (Audio)
1. Audio files are retained for **30 days** after recording creation (`recordings.created_at`)
2. A scheduled cleanup permanently deletes audio objects from storage after 30 days
3. Recordings retain metadata, transcripts, and insights after audio is purged
4. If audio is purged, the UI shows "Audio expired" and disables playback

#### FR11: Storage
1. Cloudflare R2 for audio files (direct upload using presigned URLs generated by the custom backend)
2. PostgreSQL for metadata, transcripts, insights, job queue
3. Presigned URLs with 1-hour expiry for secure access
4. IndexedDB for client-side recording backup

#### FR12: Settings (BFF-Compatible)

Settings must be available via the BFF because browser extensions and mobile apps are first-class clients.

1. User can view/update profile fields: display name, avatar
2. User can select a default template
3. User can set transcription language preference
4. User can toggle appearance: light/dark/system
5. User can toggle "auto-generate insights" (default can be ON)
6. User can log out
7. User can delete account (requires server-side coordination to delete user data)

### Non-Functional Requirements

#### NFR1: Performance
- API response time (p95): < 200ms for non-transcription endpoints
- Upload speed: Support concurrent chunk uploads
- Transcription: Background processing, no blocking

#### NFR2: Reliability
- System uptime: 99.5%
- Job retry with exponential backoff (max 3 attempts)
- Graceful degradation when AI services unavailable

#### NFR3: Scalability
- Concurrent users: Support 100 simultaneous users
- Storage: Unlimited via Cloudflare R2
- Job queue: Handle 500 pending jobs

#### NFR4: Security
- 100% user data isolation via server-side authorization checks (no cross-user access)
- Presigned URLs for all file access
- No direct database access without user context
- Password hashing handled by Supabase Auth
- JWT token validation on all protected routes

### Authorization Model

- The API derives `user_id` from the verified token (JWT `sub`).
- The API never accepts `user_id` from the client payload.
- Every read/write query is scoped to the authenticated `user_id`.

#### NFR5: Accessibility
- WCAG 2.1 AA compliance
- Keyboard navigation for all features
- Screen reader support for transcripts
- High contrast mode support

## Technical Design

### Self-Hosted Deployment (Docker + Traefik)

The v2 core target is **100% Docker containers** with **Traefik** as a local reverse proxy.

Local development hostnames:

- Frontend: `http://omniscribe.localhost`
- Backend API: `http://api.omniscribe.localhost`
- Auth (GoTrue): `http://auth.omniscribe.localhost`

### Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Frontend (Web App)                           │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐ │
│   │  Recorder   │  │  Uploader   │  │ Transcript  │  │ Insights  │ │
│   │  Component  │  │  Component  │  │    View     │  │   View    │ │
│   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └─────┬─────┘ │
│          │                │                │                │       │
│   ┌──────┴────────────────┴────────────────┴────────────────┴─────┐ │
│   │                    State Management (Zustand)                 │ │
│   └───────────────────────────────┬───────────────────────────────┘ │
└───────────────────────────────────┼─────────────────────────────────┘
                                    │
              ┌─────────┴─────────┐
                │ Supabase Auth     │
                │ (GoTrue, self-hosted)
                │   (JWT Issuer)    │
              └─────────┬─────────┘
                  │
              ┌─────────┴─────────┐
              │   FastAPI API     │
              │ (Custom Backend)  │
              └─────────┬─────────┘
                  │
┌───────────────────────────────────┼─────────────────────────────────┐
        │                  PostgreSQL (self-hosted)                            │
│  ┌──────────┐ ┌──────────────┐ ┌──────────┐ ┌───────────────────────┐  │
│  │recordings│ │transcriptions │ │ insights │ │       job_queue       │  │
│  └──────────┘ └──────────────┘ └──────────┘ └───────────────────────┘  │
└───────────────────────────────────┬─────────────────────────────────┘
                  │
              ┌─────────┴─────────┐
              │  Worker Service   │
              │  (Self-Hosted)    │
              └─────────┬─────────┘
                  │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
  ┌─────────┴─────────┐ ┌────────┴────────┐ ┌─────────┴─────────┐
  │   Faster-Whisper  │ │   OpenRouter    │ │  File Storage (*)  │
  │   (Transcription) │ │   (Insights)    │ │ (R2 or alternative)│
  └───────────────────┘ └─────────────────┘ └───────────────────┘

(*) Storage is intentionally decoupled; v2 can use R2 (recommended) without requiring Supabase Storage.
```

### Data Model

#### Tables

```sql
-- Users table (managed by Supabase Auth)
-- auth.users

-- Enum Types
CREATE TYPE recording_status AS ENUM (
  'recording',
  'paused',
  'stopping',
  'uploading',
  'uploaded',
  'stopped',
  'failed'
);

CREATE TYPE transcription_status AS ENUM (
  'queued',
  'processing',
  'completed',
  'failed',
  'cancelled'
);

CREATE TYPE insight_status AS ENUM (
  'queued',
  'processing',
  'completed',
  'failed',
  'cancelled'
);

CREATE TYPE job_process AS ENUM (
  'capture',
  'transcription',
  'insight_generation'
);

CREATE TYPE job_status AS ENUM (
  'pending',
  'processing',
  'completed',
  'failed',
  'cancelled'
);

CREATE TYPE theme_preference AS ENUM (
  'light',
  'dark',
  'system'
);

-- Templates
CREATE TABLE templates (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code TEXT NOT NULL,
  name TEXT NOT NULL,
  description TEXT,
  system_prompt TEXT NOT NULL,
  insight_config JSONB NOT NULL,
  sort_order INTEGER NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  CONSTRAINT templates_code_unique UNIQUE (code)
);

-- Recordings
CREATE TABLE recordings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  template_id UUID REFERENCES templates(id),
  file_key TEXT,
  title TEXT NOT NULL,
  duration_ms BIGINT,
  file_size BIGINT,
  mime_type TEXT,
  recording_location TEXT,
  multipart_upload_id TEXT,
  status recording_status NOT NULL,
  error_message TEXT,
  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  deleted_at TIMESTAMPTZ,
  is_pinned BOOLEAN NOT NULL DEFAULT FALSE,
  pinned_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_recordings_user_created_at ON recordings(user_id, created_at DESC);
CREATE INDEX idx_recordings_deleted_at ON recordings(is_deleted, deleted_at);
CREATE INDEX idx_recordings_user_template ON recordings(user_id, template_id);
CREATE INDEX idx_recordings_user_pinned ON recordings(user_id, is_pinned);

-- Transcriptions
CREATE TABLE transcriptions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  content TEXT NOT NULL,
  language TEXT,
  confidence_score NUMERIC(4,3),
  segments JSONB,
  word_count INTEGER,
  status transcription_status NOT NULL,
  error_message TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  recording_id UUID NOT NULL REFERENCES recordings(id) ON DELETE CASCADE,
  CONSTRAINT transcriptions_recording_unique UNIQUE (recording_id)
);

ALTER TABLE transcriptions ADD COLUMN content_tsv tsvector;
CREATE INDEX idx_transcriptions_content_tsv ON transcriptions USING GIN (content_tsv);

-- Insights
CREATE TABLE insights (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  content JSONB NOT NULL,
  model_used TEXT,
  prompt_tokens INTEGER,
  completion_tokens INTEGER,
  status insight_status NOT NULL,
  error_message TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  recording_id UUID NOT NULL REFERENCES recordings(id) ON DELETE CASCADE,
  CONSTRAINT insights_recording_unique UNIQUE (recording_id)
);

-- Job Queue
CREATE TABLE job_queue (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  recording_id UUID NOT NULL REFERENCES recordings(id) ON DELETE CASCADE,
  job_type job_process NOT NULL,
  status job_status NOT NULL DEFAULT 'pending',
  attempts INTEGER NOT NULL DEFAULT 0,
  max_attempts INTEGER NOT NULL DEFAULT 3,
  next_retry_at TIMESTAMPTZ,
  error_code TEXT,
  error_details JSONB,
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_job_queue_pending ON job_queue(status, next_retry_at, created_at);
CREATE INDEX idx_job_queue_recording_job_type ON job_queue(recording_id, job_type);

-- User Preferences (BFF settings shared across clients)
CREATE TABLE user_preferences (
  user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  full_name TEXT,
  avatar_url TEXT,
  default_template_id UUID REFERENCES templates(id),
  preferred_ai_model TEXT,
  transcription_language TEXT,
  theme theme_preference NOT NULL DEFAULT 'system',
  auto_generate_insights BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Idempotency Keys (retry-safe writes)
CREATE TABLE idempotency_keys (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  idempotency_key TEXT NOT NULL,
  request_method TEXT NOT NULL,
  request_path TEXT NOT NULL,
  request_hash TEXT NOT NULL,
  response_status INTEGER NOT NULL,
  response_body JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  CONSTRAINT idempotency_keys_user_key_unique UNIQUE (user_id, idempotency_key)
);

CREATE INDEX idx_idempotency_keys_user_created_at ON idempotency_keys(user_id, created_at DESC);
```

#### Data Isolation (No DB RLS)

RLS is not required in v2 core. User isolation is enforced at the API layer by scoping all queries to the authenticated user.

### API/Interface

#### REST Endpoints (Custom Backend API)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/uploads/multipart` | Initiate R2 multipart upload (returns upload_id + presigned part URLs) |
| POST | `/uploads/multipart/:upload_id/parts` | Get/refresh presigned URLs for part uploads |
| POST | `/uploads/multipart/:upload_id/complete` | Complete multipart upload (commit parts) |
| POST | `/uploads/multipart/:upload_id/abort` | Abort multipart upload |
| POST | `/recordings` | Create recording metadata |
| GET | `/recordings` | List user's recordings |
| GET | `/recordings/:id` | Get recording details |
| PATCH | `/recordings/:id` | Update recording metadata |
| DELETE | `/recordings/:id` | Soft delete recording |
| POST | `/recordings/:id/restore` | Restore soft-deleted recording |
| POST | `/recordings/:id/pin` | Pin recording for quick access |
| DELETE | `/recordings/:id/pin` | Unpin recording |
| POST | `/recordings/:id/transcribe` | Start transcription job |
| POST | `/recordings/:id/insights` | Generate insights |
| POST | `/recordings/:id/export` | Export recording with transcript/insights |
| GET | `/recordings/:id/transcript` | Get transcript |
| GET | `/recordings/:id/insights` | Get insights |
| GET | `/templates` | List available templates |
| GET | `/jobs` | List user's jobs |
| POST | `/jobs/:id/cancel` | Cancel a job |

#### API Contract (v2)

Base URLs (local dev via Traefik):

- Frontend: `http://omniscribe.localhost`
- API: `http://api.omniscribe.localhost`
- Auth (GoTrue): `http://auth.omniscribe.localhost`

##### Authentication

All protected endpoints require:

- `Authorization: Bearer <access_token>`

The API derives the authenticated user as:

- `user_id = JWT.sub`

The API never accepts `user_id` from the client.

##### Content Type

- Request/response JSON: `Content-Type: application/json`

##### Idempotency

For retry-safe writes, the API supports an **idempotency key**:

- Header: `Idempotency-Key: <opaque-string>`
- Scope: per authenticated user + endpoint
- Behavior: if the same key is replayed, the API returns the same response (status + body) as the first successful attempt.
- Retention: idempotency records are retained for at least 24 hours.

Endpoints that should be called with `Idempotency-Key`:

- `POST /recordings`
- `POST /uploads/multipart`
- `POST /recordings/:id/transcribe`
- `POST /recordings/:id/insights`

##### Standard Error Shape

Errors use a consistent envelope:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": {}
  }
}
```

Common error codes:

- `UNAUTHENTICATED` (401)
- `FORBIDDEN` (403)
- `NOT_FOUND` (404)
- `VALIDATION_ERROR` (422)
- `CONFLICT` (409)
- `RATE_LIMITED` (429)
- `UPSTREAM_UNAVAILABLE` (503) — e.g., Faster-Whisper down

##### Pagination

List endpoints use cursor pagination:

- Request: `?limit=50&cursor=<opaque>`
- Response: `next_cursor` is `null` when there is no next page.

```json
{
  "items": [],
  "next_cursor": null
}
```

##### Polling (v2 default)

The frontend polls job/recording state every **5 seconds**:

- `GET /recordings?limit=...`
- `GET /jobs?status=processing&limit=...`

The UI should tolerate up to one poll cycle delay (≤ 5s).

---

##### Uploads: Multipart Presigned (R2)

Notes:

- Client uploads parts directly to R2 using presigned PUT URLs.
- Client must collect part ETags from PUT responses.
- Presigned URLs are short-lived; the client can request fresh URLs.

**POST `/uploads/multipart`** (protected)

Headers:

- `Idempotency-Key: <opaque-string>` (recommended)

Request:

```json
{
  "filename": "meeting.webm",
  "mime_type": "audio/webm",
  "file_size": 12345678,
  "duration_ms": 654321,
  "template_code": "meeting",
  "title": "Weekly sync"
}
```

Response:

```json
{
  "recording": {
    "id": "uuid",
    "status": "uploading"
  },
  "multipart": {
    "upload_id": "string",
    "object_key": "user/<user_id>/recordings/<recording_id>/audio",
    "part_size_bytes": 8388608,
    "presigned_parts": [
      { "part_number": 1, "url": "https://..." },
      { "part_number": 2, "url": "https://..." }
    ],
    "expires_in_seconds": 3600
  }
}
```

**POST `/uploads/multipart/:upload_id/parts`** (protected)

Request:

```json
{
  "part_numbers": [3, 4, 5]
}
```

Response:

```json
{
  "upload_id": "string",
  "presigned_parts": [
    { "part_number": 3, "url": "https://..." },
    { "part_number": 4, "url": "https://..." },
    { "part_number": 5, "url": "https://..." }
  ],
  "expires_in_seconds": 3600
}
```

**POST `/uploads/multipart/:upload_id/complete`** (protected)

Request:

```json
{
  "parts": [
    { "part_number": 1, "etag": "\"etag1\"" },
    { "part_number": 2, "etag": "\"etag2\"" }
  ]
}
```

Response:

```json
{
  "recording": {
    "id": "uuid",
    "status": "uploaded",
    "file_key": "user/<user_id>/recordings/<recording_id>/audio",
    "file_size": 12345678,
    "mime_type": "audio/webm"
  }
}
```

**POST `/uploads/multipart/:upload_id/abort`** (protected)

Response:

```json
{ "aborted": true }
```

---

##### Recordings

Recording summary object:

Notes:

- The API uses `template_code` (human-readable) while the DB stores `recordings.template_id` as a FK to `templates.id`.

```json
{
  "id": "uuid",
  "title": "string",
  "template_code": "meeting",
  "status": "recording|paused|stopping|uploading|uploaded|stopped|failed",
  "duration_ms": 654321,
  "mime_type": "audio/webm",
  "file_size": 12345678,
  "is_pinned": false,
  "is_deleted": false,
  "deleted_at": null,
  "created_at": "2026-01-04T00:00:00Z"
}
```

**POST `/recordings`** (protected)

Creates metadata for in-browser recording flows (when upload is not initiated yet).

Headers:

- `Idempotency-Key: <opaque-string>` (recommended)

Request:

```json
{
  "title": "string",
  "template_code": "general"
}
```

Response:

```json
{ "recording": { "id": "uuid", "status": "recording" } }
```

**GET `/recordings`** (protected)

Query params:

- `status` (optional)
- `template_code` (optional)
- `pinned` (optional boolean)
- `include_deleted` (optional boolean; default false)
- `q` (optional; searches title + transcript)
- `limit`, `cursor`

Response:

```json
{
  "items": [ { "id": "uuid" } ],
  "next_cursor": null
}
```

**GET `/recordings/:id`** (protected)

Response:

```json
{ "recording": { "id": "uuid" } }
```

**PATCH `/recordings/:id`** (protected)

Request:

```json
{ "title": "New title", "template_code": "meeting" }
```

Response:

```json
{ "recording": { "id": "uuid" } }
```

**DELETE `/recordings/:id`** (protected)

Soft delete.

Response:

```json
{ "deleted": true }
```

**POST `/recordings/:id/restore`** (protected)

Response:

```json
{ "restored": true }
```

**POST `/recordings/:id/pin`** (protected)

Response:

```json
{ "pinned": true }
```

**DELETE `/recordings/:id/pin`** (protected)

Response:

```json
{ "pinned": false }
```

---

##### Jobs

Job object:

```json
{
  "id": "uuid",
  "recording_id": "uuid",
  "job_type": "transcription|insight_generation",
  "status": "pending|processing|completed|failed|cancelled",
  "attempts": 0,
  "max_attempts": 3,
  "error_message": null,
  "created_at": "2026-01-04T00:00:00Z"
}
```

**POST `/recordings/:id/transcribe`** (protected)

Headers:

- `Idempotency-Key: <opaque-string>` (recommended)

Response:

```json
{ "job": { "id": "uuid", "status": "pending" } }
```

**POST `/recordings/:id/insights`** (protected)

Headers:

- `Idempotency-Key: <opaque-string>` (recommended)

Request (optional override):

```json
{ "template_code": "meeting" }
```

Response:

```json
{ "job": { "id": "uuid", "status": "pending" } }
```

**GET `/jobs`** (protected)

Query params:

- `status` (optional)
- `recording_id` (optional)
- `limit`, `cursor`

Response:

```json
{
  "items": [ { "id": "uuid" } ],
  "next_cursor": null
}
```

**POST `/jobs/:id/cancel`** (protected)

Cancel semantics (v1 decision):

- Cancels only jobs in `pending` or `processing`.
- The worker should stop work as soon as it observes cancellation (cooperative cancellation).
- If any partial outputs were created during processing, they are deleted (e.g., partial transcription rows/segments or partial insight JSON).
- If a job is already terminal (`completed`, `failed`, `cancelled`), return `CONFLICT`.

Response:

```json
{ "cancelled": true }
```

---

##### Templates

**GET `/templates`** (public or protected)

Response:

```json
{
  "items": [
    {
      "id": "meeting",
      "name": "Meeting",
      "description": "string",
      "is_active": true
    }
  ]
}
```

#### Realtime Channels

Realtime updates are optional in v2 core. v2 core defaults to **polling every 5 seconds** for job/recording status.

If realtime is implemented later, prefer one of:

- WebSockets/SSE from the custom backend, or
- lightweight polling for job/recording status.

### Dependencies

#### Frontend
- Next.js (App Router) with TypeScript
- Zustand for state management
- @supabase/supabase-js (Auth client for GoTrue)
- Multipart upload client (chunking + direct-to-R2 via presigned URLs)
- Web Audio API for waveform visualization
- IndexedDB (idb library) for local backup

#### Backend
- Supabase Auth (GoTrue, self-hosted)
- PostgreSQL (self-hosted)
- Cloudflare R2 (direct)
- Faster-Whisper (self-hosted, Python)
- OpenRouter API (Claude 3.5 Sonnet)

## Acceptance Criteria

### Landing Page
- [ ] Landing page loads without authentication
- [ ] Features section displays key product capabilities
- [ ] Sign Up button navigates to registration
- [ ] Login button navigates to sign-in
- [ ] Page is responsive on mobile and desktop

### Authentication
- [ ] User can register with email/password
- [ ] User can sign in with Google OAuth
- [ ] User can reset password via email
- [ ] Sessions persist across browser refresh
- [ ] Expired sessions redirect to login
- [ ] Successful login redirects to dashboard

### Dashboard & Navigation
- [ ] Dashboard displays all user recordings
- [ ] Sidebar shows All Recordings as default view
- [ ] Sidebar shows template categories (Classroom, Meeting, Interview, Brainstorm, General)
- [ ] Sidebar shows Pinned Recordings section
- [ ] Clicking template category filters recordings
- [ ] Search filters recordings by title and transcript content
- [ ] Template and Status filters work (wireframe chips)
- [ ] Sorting works (newest/oldest/duration)
- [ ] Sidebar collapses on mobile devices

### Recording
- [ ] User can start/stop recording in browser
- [ ] User can pause/resume recording
- [ ] Waveform displays during recording
- [ ] Recording auto-saves to IndexedDB every 30 seconds
- [ ] Recording limits to 2 hours maximum
- [ ] Recording recovers after page refresh

### Upload
- [ ] User can drag-and-drop audio files
- [ ] Upload shows progress percentage
- [ ] Upload resumes after network failure
- [ ] Invalid formats are rejected with message
- [ ] Files over 500MB are rejected

### Transcription
- [ ] User can initiate transcription manually
- [ ] Status updates refresh via polling (≤ 5s delay)
- [ ] User can cancel in-progress transcription
- [ ] Failed transcription shows retry option
- [ ] Word-level timestamps are stored

### AI Insights
- [ ] User can select template before generating
- [ ] Insights generate with correct template structure
- [ ] Token usage is displayed
- [ ] Failed generation shows retry option

### Organization
- [ ] User can set recording title
- [ ] Search finds text within transcripts
- [ ] User can pin recordings for quick access
- [ ] Pinned recordings appear in Pinned section
- [ ] User can unpin recordings
- [ ] User can export recordings in TXT format
- [ ] User can export recordings in PDF format
- [ ] User can export recordings in Markdown format
- [ ] User can export recordings in JSON format
- [ ] Soft delete marks a recording as deleted
- [ ] Deleted recordings are accessible via Status filter and can be restored within the retention window
- [ ] Auto-cleanup removes 7-day-old deleted items
- [ ] Audio objects older than 30 days are purged automatically; transcripts/insights remain available

### Settings
- [ ] User can view/edit display name and avatar
- [ ] User can set default template
- [ ] User can set transcription language preference
- [ ] User can toggle appearance (light/dark/system)
- [ ] User can toggle auto-generate insights
- [ ] User can log out
- [ ] User can delete account (with confirmation)

### Security
- [ ] Cross-user data access is blocked by API authorization checks
- [ ] Presigned URLs expire after 1 hour
- [ ] Unauthenticated requests are rejected

### BFF (Backend-for-Frontend)

The FastAPI service is the **BFF** for all clients (web app, browser extensions, mobile apps).

- [ ] All product functionality is reachable via the BFF API (no client-to-DB access)
- [ ] Auth model works for non-browser clients: `Authorization: Bearer <access_token>` (no cookie-only assumptions)
- [ ] CORS is configured for browser clients (web app + extensions) without weakening auth
- [ ] API responses follow the standard error envelope for all failures
- [ ] Cursor pagination works consistently on list endpoints
- [ ] Idempotency works on all retryable write endpoints using `Idempotency-Key`
- [ ] Job cancellation semantics are enforced (cancel stops processing + deletes partial outputs)

## Edge Cases

### Recording
- **Browser tab closes during recording**: Recover from IndexedDB on next visit
- **Microphone permission denied**: Show clear error with instructions
- **Recording exceeds 2 hours**: Auto-stop and save
- **IndexedDB full**: Show warning, continue recording without backup

### Upload
- **Network fails mid-upload**: Resume from last chunk on reconnect
- **Unsupported format uploaded**: Reject immediately with format list
- **File corrupted**: Detect on processing, notify user

### Transcription
- **Faster-Whisper service down**: Queue job, retry when available
- **Language detection fails**: Fall back to English
- **Audio has no speech**: Return empty transcript with message
- **Job cancelled mid-processing**: Stop processing and delete any partial outputs created during the job

### AI Insights
- **OpenRouter rate limited**: Queue with exponential backoff
- **Response exceeds token limit**: Truncate transcript, retry
- **Malformed LLM response**: Retry up to 3 times, then fail with message

### Deletion
- **User deletes then requests recovery on day 7**: Allow if not yet purged
- **Cascade delete fails**: Log error, retry in next cleanup cycle

## Testing and Acceptance Criteria (Implementation-Grade)

This project is primarily a **BFF**. The API must be correct and stable because it will be consumed by:

- The web app (Next.js)
- Browser extensions
- Mobile apps

Testing requirements are therefore focused on **contract stability**, **auth correctness**, and **user isolation**.

### Test Environments

- Local: Docker Compose stack (Postgres + GoTrue + FastAPI + Worker + Faster-Whisper)
- External dependencies:
  - OpenRouter: stubbed/mocked for most tests; one optional “smoke” test gated by env var
  - R2: use an S3-compatible test service (MinIO) for automated tests, or run against a dedicated test bucket

### Required Automated Suites

#### 1) BFF Contract Tests (API Shape)

Applies to **every endpoint** in the API contract.

- Response content-type is JSON for success and errors
- Error envelope matches:
  - `error.code` (string), `error.message` (string), `error.details` (object)
- Status code mapping is consistent:
  - 401 unauthenticated, 403 forbidden, 404 not found, 409 conflict, 422 validation
- Cursor pagination contract:
  - `items` is always an array
  - `next_cursor` is `null` or a string
- Backward compatibility rule:
  - Existing fields are never removed or renamed within v1

#### 2) Authentication Tests (Bearer Token)

- Missing `Authorization` header → 401 `UNAUTHENTICATED`
- Malformed header (not `Bearer`) → 401
- Expired access token → 401
- Invalid signature / wrong key → 401
- Token valid but user no longer exists → 401 or 403 (choose 401 for simplicity)

#### 3) Authorization / Isolation Tests (No DB RLS)

Create two users: `userA`, `userB`. For each endpoint below, verify cross-user access is blocked.

- Recordings:
  - `GET /recordings/:id` (A cannot access B’s)
  - `PATCH /recordings/:id`
  - `DELETE /recordings/:id`
  - `POST /recordings/:id/restore`
  - `POST /recordings/:id/pin` and `DELETE /recordings/:id/pin`
  - `POST /recordings/:id/transcribe`
  - `POST /recordings/:id/insights`
  - `POST /recordings/:id/export`
  - `GET /recordings/:id/transcript`
  - `GET /recordings/:id/insights`
- Jobs:
  - `GET /jobs?recording_id=...` returns only caller-owned jobs
  - `POST /jobs/:id/cancel` (A cannot cancel B’s)
- Uploads:
  - `POST /uploads/multipart/:upload_id/parts` (A cannot refresh B’s parts)
  - `POST /uploads/multipart/:upload_id/complete` (A cannot complete B’s upload)
  - `POST /uploads/multipart/:upload_id/abort` (A cannot abort B’s upload)

Expected behavior:

- Prefer `404 NOT_FOUND` for resources not owned by the user (to avoid leaking existence).

#### 4) Idempotency Tests (`Idempotency-Key`)

For each endpoint:

- `POST /recordings`
- `POST /uploads/multipart`
- `POST /recordings/:id/transcribe`
- `POST /recordings/:id/insights`

Verify:

- Same `Idempotency-Key` replay returns the same response (status + body)
- Different `Idempotency-Key` creates a new resource
- Same key with different request body returns `CONFLICT` (prevents key re-use across different inputs)
- Idempotency is scoped to authenticated user (userA key reuse must not affect userB)

#### 5) Multipart Upload Tests (Presigned URLs)

- Create upload returns:
  - recording id
  - upload id
  - object key
  - part size
  - presigned part URLs
- Part upload:
  - Upload part succeeds and returns an ETag
  - Retry the same part upload is safe (client-side)
- Complete upload:
  - Completes with correct ETags, sets recording status to `uploaded`, persists `file_key/file_size/mime_type`
  - Invalid or missing ETag → 422
- Abort upload:
  - Aborting prevents completion
- Security:
  - Presigned URLs expire and fail after TTL
  - User cannot obtain presigned URLs for another user’s upload_id

#### 6) Job + Worker Pipeline Tests

- Queuing:
  - Starting transcription/insights creates a `job_queue` row with `pending`
- Claiming:
  - Only one worker can claim a job (atomic claim)
- Retry:
  - Failure increments attempts and schedules `next_retry_at` with backoff
  - After `max_attempts`, job becomes `failed`
- Cancellation (v1 semantics):
  - `POST /jobs/:id/cancel` on `pending` cancels immediately
  - `POST /jobs/:id/cancel` on `processing` cancels cooperatively
  - Cancellation deletes partial outputs if they exist
  - Cancelling a terminal job returns 409 `CONFLICT`
- Stale recovery:
  - A job stuck in `processing` beyond the stale threshold is returned to `pending` (or failed) per policy

#### 7) Transcription Output Tests

- Completed transcription creates exactly one `transcriptions` row per recording
- Word timestamps present (segments/words) when configured
- Search index (`content_tsv`) is updated

#### 8) Insights Output Tests

- Completed insights creates exactly one `insights` row per recording
- Stores `model_used`, `prompt_tokens`, `completion_tokens`
- On malformed model output, retries up to 3 then fails

#### 9) Search Tests

- `GET /recordings?q=...` returns matches from:
  - title
  - transcript content
- Deleted recordings excluded by default; included only with `include_deleted=true`
- Cross-user queries never leak results

#### 10) Export Tests

- Export returns valid output for each supported format: TXT, PDF, Markdown, JSON
- Export includes transcript and insights
- Export works even if audio was purged (30-day retention); content exports still succeed

#### 11) Retention + Cleanup Tests

- Soft delete cleanup:
  - Deleted recordings older than 7 days are purged (DB + storage)
- Audio retention purge (30 days):
  - Audio object is deleted from storage
  - Recording keeps transcript/insights
  - Playback is disabled in UI state when audio missing

#### 12) Multi-Client (BFF) Compatibility Tests

Run a minimal smoke suite with different clients:

- Web app (browser): CORS allows `http://omniscribe.localhost`
- Browser extension: CORS allows extension origin(s) configured by deployment (explicit allowlist)
- Mobile app: same Bearer token auth works without browser-only assumptions

At minimum, verify the same API flows work for each client type:

- Login (GoTrue) → obtain access token
- Call BFF endpoints with Bearer token
- Upload → transcribe → insights

## Open Questions

1. **Offline Support**: Should recordings work fully offline with later sync, or keep it to best-effort IndexedDB backup only?
2. **Mobile**: What level of mobile browser support is required for v1 (recording + upload)?
