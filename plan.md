# Implementation Plan

**Feature Branch**: 001-omniscribe-v2-core
**Specification**: [spec.md](spec.md)
**Created**: 2026-01-03

## Specifications Covered
- [spec.md](spec.md) - OmniScribe v2 Core Specification

## v1 Scope (Locked)

- Landing page
- Sign up + sign in
- Settings
- Templates
- Recording + upload
- Recording detail (transcript + insights)
- Transcription
- AI insights
- Search
- Export

Policy decisions:

- Audio retention: keep audio files for 30 days only (automatic purge); transcripts/insights remain.

## Technology Stack Summary

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14 (App Router), React 19, TypeScript, Zustand, shadcn/ui, Tailwind CSS, TanStack Query |
| Backend | FastAPI (Python 3.11+), Pydantic, SQLAlchemy, Alembic, APScheduler |
| Database | PostgreSQL 15+ (self-hosted), JSONB, tsvector full-text search |
| Auth | Supabase GoTrue (self-hosted JWT issuer), Email/Password + Google OAuth |
| Storage | Cloudflare R2 (direct), multipart presigned uploads (custom) |
| AI Services | Faster-Whisper (self-hosted), OpenRouter API (Claude 3.5 Sonnet) |

### Architecture Notes (Decision)

- Supabase is used for **Auth (JWT issuer)**.
- The application API is **custom FastAPI** (not Supabase Edge Functions).
- Realtime is optional for v2 core; default to polling every **5 seconds** unless needed.

### JWT Verification Strategy (Chosen)

- Primary: remote verification by calling the self-hosted GoTrue service to resolve the current user from the access token.
- Fallback: local JWT verification using the GoTrue JWKS endpoint if remote verification is unavailable.

Concrete endpoints (local dev via Traefik):

- Remote verification: `GET http://auth.omniscribe.localhost/auth/v1/user` with `Authorization: Bearer <access_token>`
- JWKS: `GET http://auth.omniscribe.localhost/auth/v1/.well-known/jwks.json`

Auth settings (v2 decisions):

- Email confirmations: OFF
- Access token (JWT) lifetime: 60 minutes
- Refresh tokens: ON

Authorization is enforced in the API: every DB query is scoped to the authenticated `user_id`.

## Service Architecture (Containers)

| Service | Port | Purpose |
|---------|------|---------|
| Traefik | 80 | Local reverse proxy + routing by hostname |
| Frontend | 3000 | Next.js web application |
| Backend | 8000 | FastAPI REST API |
| Worker | - | Background job processor (APScheduler) |
| PostgreSQL | 5432 | Primary database |
| GoTrue | 9999 | Supabase Authentication (JWT issuer) |
| Faster-Whisper | 8080 | Transcription service |

Notes:

- Local development uses Traefik hostnames:
   - Frontend: `http://omniscribe.localhost`
   - Backend API: `http://api.omniscribe.localhost`
   - Auth (GoTrue): `http://auth.omniscribe.localhost`

- GoTrue + PostgreSQL are self-hosted as containers for the self-hosted deployment target.
- If you later add an API gateway, ensure it does not conflict with the FastAPI port.

---

## Implementation Phases

### Phase 1: Infrastructure & Docker Compose
**Goal**: Establish containerized development environment with all required services
**Duration**: 1-2 sessions
**TDD Focus**: Health check tests for each service

#### Tasks
1. **Create Docker Compose configuration**
   - Define required services with proper networking (Traefik, Frontend, Backend, Worker, PostgreSQL, GoTrue, Faster-Whisper)
   - Configure volume mounts for persistence
   - Set up health checks for each container
   - Depends on: None
   - Complexity: Medium

2. **Configure environment variables**
   - Create `.env.example` with all required variables
   - Document environment variable purposes
   - Set up `.env.local` for development
   - Depends on: Task 1
   - Complexity: Low

3. **Set up PostgreSQL with initial schema**
   - Use self-hosted PostgreSQL container
   - Enable required extensions (uuid-ossp/pgcrypto as needed)
   - Establish migration role vs runtime role separation
   - Depends on: Task 1
   - Complexity: Low

4. **Configure GoTrue + local OAuth redirects**
   - Configure GoTrue (email/password + Google OAuth)
   - Set Google OAuth redirect URLs to the local Traefik domains:
     - `http://omniscribe.localhost/*`
   - Capture JWKS/JWT settings for backend verification
   - Set auth decisions: email confirm OFF, JWT 60 minutes, refresh tokens ON
   - Depends on: Task 3
   - Complexity: Medium

5. **Set up Faster-Whisper service**
   - Configure Whisper Docker container
   - Expose HTTP API on port 8080
   - Configure model selection (base vs large-v3)
   - Depends on: Task 1
   - Complexity: Medium

6. **Verify R2 connectivity**
   - Configure Cloudflare R2 bucket and credentials
   - Test presigned URL generation from the custom backend
   - Verify upload/download operations
   - Depends on: Task 4
   - Complexity: Low

#### Acceptance Criteria
- [ ] `docker-compose up` starts all configured services
- [ ] All health checks pass within 60 seconds
- [ ] PostgreSQL accepts connections
- [ ] R2 bucket is accessible for read/write
- [ ] Faster-Whisper responds to health endpoint

---

### Phase 2: Database Schema & Migrations
**Goal**: Implement complete data model (API-enforced isolation; no DB RLS)
**Duration**: 1-2 sessions
**TDD Focus**: Migration tests, authorization verification tests

#### Tasks
1. **Create Alembic migration infrastructure**
   - Initialize Alembic in backend project
   - Configure connection to PostgreSQL
   - Set up migration versioning
   - Depends on: Phase 1
   - Complexity: Low

2. **Create enum types migration**
   - `recording_status`: recording, paused, stopping, uploading, uploaded, stopped, failed
   - `transcription_status`: queued, processing, completed, failed, cancelled
   - `insight_status`: queued, processing, completed, failed, cancelled
   - `job_process`: capture, transcription, insight_generation
   - `job_status`: pending, processing, completed, failed, cancelled
   - Depends on: Task 1
   - Complexity: Low

3. **Create templates table migration**
   - Schema: id, code, name, description, system_prompt, insight_config (JSONB), sort_order, is_active, timestamps
   - Add unique constraint on `code`
   - Depends on: Task 2
   - Complexity: Low

4. **Create recordings table migration**
   - Schema: id, user_id (FK→auth.users), template_id (FK), file_key/path (R2 object key), title, duration_ms, file_size, mime_type, recording_location, multipart_upload_id, status, error_message, is_deleted, deleted_at, is_pinned, pinned_at, created_at
   - Add indexes: (user_id, created_at DESC), (is_deleted, deleted_at), (user_id, template_id), (user_id, is_pinned)
   - Depends on: Task 3
   - Complexity: Medium

5. **Create transcriptions table migration**
   - Schema: id, user_id (FK→auth.users), recording_id (FK, UNIQUE), content, language, confidence_score, segments (JSONB), word_count, status, error_message, timestamps
   - Add tsvector column for full-text search
   - Add GIN index on tsvector column
   - Depends on: Task 4
   - Complexity: Medium

6. **Create insights table migration**
   - Schema: id, user_id (FK→auth.users), recording_id (FK, UNIQUE), content (JSONB), model_used, prompt_tokens, completion_tokens, status, error_message, timestamps
   - Depends on: Task 4
   - Complexity: Low

7. **Create job_queue table migration**
   - Schema: id, user_id (FK→auth.users), recording_id (FK→recordings), job_type, status, attempts/max_attempts, next_retry_at, error details, started/completed timestamps, created_at
   - Add indexes for pending jobs and recording/job_type filtering
   - Depends on: Task 4
   - Complexity: Medium

8. **Create idempotency_keys table migration**
   - Purpose: retry-safe writes for create recording/upload/start jobs
   - Schema: id, user_id (FK→auth.users), idempotency_key (TEXT), request_method, request_path, request_hash, response_status, response_body (JSONB), created_at
   - Constraint: UNIQUE (user_id, idempotency_key)
   - Depends on: Task 4
   - Complexity: Medium

9. **Enforce user-ownership invariants (no DB RLS)**
   - Ensure every table that stores user data includes `user_id`
   - Add indexes to support common user-scoped queries
   - Confirm all reads/writes are intended to be user-scoped by the API
   - Depends on: Tasks 4-7
   - Complexity: Medium

10. **Seed system templates**
   - meeting: summary, action_items, decisions, open_questions
   - interview: background, skills, notable_answers, concerns, impression
   - classroom: topic, key_concepts, examples, summary, study_questions
   - brainstorm: ideas, themes, next_steps, parking_lot
   - general: summary, key_points, action_items
   - Depends on: Task 3
   - Complexity: Medium

11. **Create user_preferences table migration (settings)**
   - Purpose: BFF settings shared across web/extension/mobile clients
   - Schema: user_id (PK/FK→auth.users), full_name, avatar_url, default_template_id, preferred_ai_model, transcription_language, theme (light/dark/system), auto_generate_insights, timestamps
   - Depends on: Task 3
   - Complexity: Medium

#### Acceptance Criteria
- [ ] All migrations apply cleanly (`alembic upgrade head`)
- [ ] All tables created with correct schemas
- [ ] All enums registered
- [ ] Every user-owned table includes `user_id`
- [ ] Templates seeded with correct system_prompt and insight_config
- [ ] Indexes created for query optimization
- [ ] Cross-user data access blocked (verified by test)

---

### Phase 3: Authentication System
**Goal**: Implement complete auth flow with Supabase GoTrue
**Duration**: 1-2 sessions
**TDD Focus**: Auth flow E2E tests, JWT validation tests

#### Tasks
1. **Set up GoTrue auth client in Next.js**
   - Install @supabase/supabase-js (Auth client)
   - Configure client to point to the self-hosted GoTrue endpoint
   - Set up auth state listener/session persistence
   - Depends on: Phase 1
   - Complexity: Low

2. **Implement email/password registration**
   - Create signup form component (shadcn/ui)
   - Implement Supabase signUp call
   - Email confirmations are OFF; treat signup as immediate (no confirm step)
   - Depends on: Task 1
   - Complexity: Medium

3. **Implement email/password login**
   - Create login form component
   - Implement Supabase signInWithPassword
   - Handle session persistence
   - Depends on: Task 1
   - Complexity: Low

4. **Implement Google OAuth (optional)**
   - Configure Google OAuth in Supabase
   - Add Google sign-in button
   - Handle OAuth callback
   - Depends on: Task 1
   - Complexity: Medium

5. **Implement password reset flow**
   - Create forgot password form
   - Implement Supabase resetPasswordForEmail
   - Create password update form
   - Depends on: Task 1
   - Complexity: Medium

6. **Implement logout**
   - Add logout button to UI
   - Implement Supabase signOut
   - Clear local state on logout
   - Depends on: Task 1
   - Complexity: Low

7. **Configure JWT validation in FastAPI**
   - Implement token validation middleware
   - Primary: call GoTrue to resolve the current user from the access token
   - Fallback: verify JWT locally using GoTrue JWKS
   - Extract `user_id` from the verified token (JWT `sub`) for authorization scoping
   - Depends on: Phase 1
   - Complexity: Medium

8. **Implement auth API endpoints**
   - Not required for v2 core (frontend talks directly to Supabase Auth)
   - Optional: a `/auth/whoami` or `/session` endpoint for debugging token parsing
   - Depends on: Task 7
   - Complexity: Medium

9. **Create protected route middleware (Next.js)**
   - Check auth state before rendering protected pages
   - Redirect unauthenticated users to login
   - Preserve intended destination for post-login redirect
   - Depends on: Task 1
   - Complexity: Medium

#### Acceptance Criteria
- [ ] User can register with email/password
- [ ] User can login with email/password
- [ ] User can login with Google OAuth
- [ ] User can reset password via email
- [ ] JWT attached to all API requests
- [ ] FastAPI validates JWT on protected endpoints
- [ ] Session persists across browser refresh
- [ ] Expired sessions redirect to login
- [ ] Successful login redirects to dashboard

---

### Phase 4: Landing Page & Dashboard UI
**Goal**: Implement public landing page and authenticated dashboard with sidebar navigation
**Duration**: 2-3 sessions
**TDD Focus**: Component tests, navigation tests, responsive design tests

#### Tasks
1. **Set up Next.js 14 App Router structure**
   - Create app directory structure
   - Configure layouts for public vs authenticated routes
   - Set up metadata and SEO
   - Depends on: Phase 3
   - Complexity: Low

2. **Configure shadcn/ui and Tailwind**
   - Initialize shadcn/ui
   - Configure Tailwind theme (colors, fonts)
   - Set up global styles
   - Depends on: Task 1
   - Complexity: Low

3. **Build Landing Page**
   - Hero section with value proposition
   - Features section (recording, transcription, insights)
   - Pricing section (if applicable)
   - Sign Up / Login CTAs
   - Responsive design (mobile/desktop)
   - Depends on: Task 2
   - Complexity: Medium

4. **Build Dashboard Layout with Sidebar**
   - Left sidebar navigation component
   - Collapsible sidebar for mobile
   - Main content area
   - Header with user menu
   - Depends on: Task 2
   - Complexity: Medium

5. **Implement Sidebar Navigation Items**
   - All Recordings (default view)
   - Template categories (Classroom, Meeting, Interview, Brainstorm, General)
   - Pinned Recordings
   - Settings
   - New Recording button
   - Depends on: Task 4
   - Complexity: Medium

6. **Build Recording List Component**
   - Display title, date, template badge, status, duration
   - Quick action buttons (play, transcribe, pin, delete)
   - Empty state for no recordings
   - Loading skeleton
   - Depends on: Task 4
   - Complexity: Medium

7. **Implement Search Bar**
   - Search input with debounce
   - Filter recordings by title and transcript content
   - Clear search functionality
   - Depends on: Task 6
   - Complexity: Medium

7a. **Implement dashboard filters + sorting (wireframes)**
   - Filter chips for Template and Status
   - Sort select: newest/oldest/duration
   - Map to BFF query params
   - Depends on: Task 6
   - Complexity: Medium

8. **Set up Zustand store**
   - User state (auth, profile)
   - UI state (sidebar open/closed, active view)
   - Recording list state
   - Depends on: Task 4
   - Complexity: Medium

9. **Configure TanStack Query**
   - Set up QueryClient provider
   - Configure default options (stale time, retry)
   - Create query hooks for recordings, templates
   - Depends on: Task 8
   - Complexity: Medium

#### Acceptance Criteria
- [ ] Landing page loads without authentication
- [ ] Features section displays key product capabilities
- [ ] Sign Up button navigates to registration
- [ ] Login button navigates to sign-in
- [ ] Page is responsive on mobile and desktop
- [ ] Dashboard displays all user recordings
- [ ] Sidebar shows All Recordings as default view
- [ ] Sidebar shows template categories
- [ ] Sidebar shows Pinned Recordings section
- [ ] Clicking template category filters recordings
- [ ] Search filters recordings by title and transcript content
- [ ] Sidebar collapses on mobile devices

---

### Phase 5: Audio Recording (Browser Capture)
**Goal**: Implement browser-based audio recording with MediaRecorder API
**Duration**: 2-3 sessions
**TDD Focus**: Recording state machine tests, IndexedDB backup tests

#### Tasks
1. **Create Recording Store (Zustand)**
   - State: status, duration, audioBlob, error
   - Actions: start, pause, resume, stop, reset
   - Depends on: Phase 4
   - Complexity: Medium

2. **Implement MediaRecorder integration**
   - Request microphone permission
   - Configure WebM/Opus codec
   - Handle dataavailable events
   - Depends on: Task 1
   - Complexity: Medium

3. **Build Recording UI Component**
   - Record/Pause/Resume/Stop buttons
   - Duration timer display
   - Status indicator
   - Depends on: Task 1
   - Complexity: Medium

4. **Implement Waveform Visualization**
   - Use Web Audio API AnalyserNode
   - Real-time frequency/amplitude display
   - Canvas-based rendering
   - Depends on: Task 2
   - Complexity: High

5. **Implement IndexedDB Auto-Backup**
   - Store audio chunks every 30 seconds
   - Use idb library for IndexedDB operations
   - Track backup timestamps
   - Depends on: Task 2
   - Complexity: Medium

6. **Implement Recording Recovery**
   - Check IndexedDB on page load
   - Prompt user to recover interrupted recording
   - Merge recovered chunks
   - Depends on: Task 5
   - Complexity: Medium

7. **Enforce 2-Hour Maximum Duration**
   - Track elapsed time
   - Auto-stop at 2 hours
   - Show warning at 1:50
   - Depends on: Task 2
   - Complexity: Low

8. **Handle Recording Status Transitions**
   - recording → paused → recording (resume)
   - recording → stopping → uploading
   - Handle errors gracefully
   - Depends on: Task 1
   - Complexity: Medium

9. **Create Recording POST API endpoint**
   - POST /recordings
   - Validate request with Pydantic
   - Create recording record with status='recording'
   - Support `Idempotency-Key` header to avoid duplicate creations on retries
   - Return recording ID
   - Depends on: Phase 2
   - Complexity: Low

#### Acceptance Criteria
- [ ] User can start recording in browser
- [ ] User can pause and resume recording
- [ ] Waveform displays during recording
- [ ] Recording auto-saves to IndexedDB every 30 seconds
- [ ] Recording limits to 2 hours maximum
- [ ] Recording recovers after page refresh
- [ ] Microphone permission denied shows clear error

---

### Phase 6: Audio Upload (Multipart Presigned)
**Goal**: Implement direct-to-R2 uploads using S3-compatible multipart presigned URLs
**Duration**: 2-3 sessions
**TDD Focus**: Retry/resume tests, part verification tests

#### Tasks
1. **Implement multipart upload create endpoint (FastAPI)**
   - POST /uploads/multipart
   - Validate file metadata (size, type)
   - Create recording (or attach to existing recording)
   - Initiate S3 multipart upload in R2
   - Support `Idempotency-Key` header to avoid duplicate uploads on client retry
   - Return `upload_id`, `object_key`, `part_size_bytes`, and initial signed part URLs
   - Depends on: Phase 2
   - Complexity: Medium

2. **Implement presign-part endpoint (FastAPI)**
   - POST /uploads/multipart/:upload_id/parts
   - Accept requested part numbers
   - Return presigned PUT URLs for those parts
   - Depends on: Task 1
   - Complexity: Medium

3. **Implement complete-multipart endpoint (FastAPI)**
   - POST /uploads/multipart/:upload_id/complete
   - Accept list of {part_number, etag}
   - Complete multipart upload in R2
   - Update recording: `file_key`, `file_size`, `mime_type`, status='uploaded'
   - Depends on: Task 1
   - Complexity: Medium

4. **Implement abort-multipart endpoint (FastAPI)**
   - POST /uploads/multipart/:upload_id/abort
   - Abort multipart upload in R2
   - Update recording status='failed' (or revert to draft)
   - Depends on: Task 1
   - Complexity: Low

5. **Build Upload UI Component (frontend)**
   - Drag-and-drop zone
   - File type validation (WebM, MP3, WAV, M4A, OGG, FLAC)
   - File size validation (500MB max)
   - Depends on: Phase 4
   - Complexity: Medium

6. **Implement multipart upload client**
   - Split file into parts (e.g., 8-16MB) and upload parts concurrently
   - Persist part progress (IndexedDB/localStorage) for retry/resume
   - Refresh presigned URLs when expired
   - Depends on: Task 5
   - Complexity: High

7. **Handle upload completion + cancellation**
   - On completion: call complete endpoint and transition recording status
   - On cancel: call abort endpoint and clear local progress
   - Depends on: Tasks 3-4, 6
   - Complexity: Medium

#### Acceptance Criteria
- [ ] User can drag-and-drop audio files
- [ ] Upload shows progress percentage
- [ ] Upload resumes after network failure (retries failed parts)
- [ ] Invalid formats are rejected with message
- [ ] Files over 500MB are rejected
- [ ] Completed uploads stored in R2
- [ ] Upload can be cancelled

---

### Phase 7: Job Queue & Worker
**Goal**: Implement PostgreSQL-backed job queue with APScheduler worker
**Duration**: 2-3 sessions
**TDD Focus**: Job state machine tests, retry logic tests, idempotency tests

#### Tasks
1. **Create Job Service in FastAPI**
   - JobService class with queue/claim/complete/fail methods
   - Use job_queue table as backing store
   - Implement atomic job claiming with SELECT FOR UPDATE
   - Depends on: Phase 2
   - Complexity: High

2. **Implement job queuing**
   - Create job with status='pending'
   - Set attempt_number=1, max_retries=3
   - Store triggered_by (user/system/retry_scheduler)
   - Depends on: Task 1
   - Complexity: Medium

3. **Implement job claiming**
   - Poll for pending jobs (oldest first)
   - Atomic claim with transaction
   - Set status='processing', started_at=now()
   - Depends on: Task 1
   - Complexity: Medium

4. **Implement job completion**
   - Set status='completed'
   - Set completed_at=now()
   - Update related entity (transcription/insight)
   - Depends on: Task 1
   - Complexity: Low

5. **Implement job failure with retry**
   - Set status='failed' if max retries exceeded
   - Otherwise, set status='pending', increment attempt_number
   - Calculate next_retry_at with exponential backoff
   - Store error_code and error_details
   - Depends on: Task 1
   - Complexity: Medium

6. **Implement job cancellation**
   - POST /jobs/:id/cancel endpoint
   - Cancel only jobs in pending/processing
   - Worker must cooperatively stop work ASAP after cancellation
   - Delete any partial outputs created during processing (partial transcription/insight records)
   - Depends on: Task 1
   - Complexity: Medium

7. **Create Worker process with APScheduler**
   - Run as a **separate Docker container**
   - Poll job_queue every **5 seconds**
   - Process one job at a time (or configurable concurrency)
   - Handle graceful shutdown
   - Depends on: Task 3
   - Complexity: Medium

8. **Implement heartbeat/stale job recovery**
   - Track last heartbeat in execution_metadata
   - Reset stale jobs (no heartbeat >5 min) to pending
   - Depends on: Task 7
   - Complexity: Medium

9. **Implement idempotency**
   - Require/support `Idempotency-Key` header for start-job endpoints
   - Persist responses using idempotency_keys table
   - Also enforce at the DB level: prevent duplicate active jobs for (recording_id, job_type)
   - Return existing job for duplicate submissions with same idempotency key
   - Depends on: Task 2
   - Complexity: Medium

10. **Implement polling-based status updates (frontend)**
   - Poll `/jobs` (and/or `/recordings/:id`) every **5 seconds**
   - Update UI status pills and progress states
   - Depends on: Phase 4
   - Complexity: Low

#### Acceptance Criteria
- [ ] Jobs queue with correct initial state
- [ ] Worker claims and processes jobs
- [ ] Failed jobs retry with exponential backoff
- [ ] Jobs fail permanently after 3 attempts
- [ ] Jobs can be cancelled
- [ ] Stale jobs are recovered
- [ ] Duplicate job submissions are rejected
- [ ] Frontend status updates refresh via polling (≤ 5s delay)

---

### Phase 8: Transcription Integration
**Goal**: Integrate Faster-Whisper for audio transcription (status via polling)
**Duration**: 2-3 sessions
**TDD Focus**: Transcription job tests, Whisper integration tests

#### Tasks
1. **Create Transcription Service**
   - TranscriptionService class
   - Handle Faster-Whisper API calls
   - Parse response with word timestamps
   - Depends on: Phase 7
   - Complexity: Medium

2. **Implement transcription job processor**
   - Claim transcription jobs from queue
   - Download audio from R2
   - Send to Faster-Whisper
   - Depends on: Task 1, Phase 7
   - Complexity: High

3. **Handle Whisper response**
   - Parse transcript text
   - Extract word-level timestamps
   - Detect language
   - Calculate confidence score
   - Depends on: Task 2
   - Complexity: Medium

4. **Store transcription results**
   - Create/update transcriptions record
   - Store segments as JSONB
   - Update tsvector for full-text search
   - Calculate word_count
   - Depends on: Task 3
   - Complexity: Medium

5. **Implement transcription API endpoint**
   - POST /recordings/:id/transcribe
   - Validate recording exists and is uploaded
   - Queue transcription job (may be triggered by "Upload & Process" flow)
   - Return job ID
   - Depends on: Task 2
   - Complexity: Low

6. **Build Transcription UI**
   - "Transcribe Now" button
   - Status indicator (queued/processing/completed/failed)
   - Progress updates (if available from Whisper)
   - Depends on: Phase 4
   - Complexity: Medium

7. **Implement polling-based transcription status**
   - Poll job/recording status every 5 seconds
   - Update UI as status changes
   - Depends on: Task 6, Phase 7
   - Complexity: Medium

8. **Handle transcription timeout**
   - Timeout after 30 minutes
   - Mark job as failed
   - Allow user retry
   - Depends on: Task 2
   - Complexity: Low

9. **Build Transcript View Component**
   - Display full transcript text
   - Word-level highlighting (clickable timestamps)
   - Language badge
   - Copy transcript button
   - Depends on: Task 6
   - Complexity: Medium

10. **Implement cancel transcription**
    - Cancel button in UI
   - Call POST /jobs/:id/cancel
   - Ensure cancellation deletes any partial transcription artifacts if created
    - Depends on: Phase 7
    - Complexity: Low

#### Acceptance Criteria
- [ ] User can initiate transcription manually
- [ ] Status updates appear via polling (≤ 5s delay)
- [ ] User can cancel in-progress transcription
- [ ] Failed transcription shows retry option
- [ ] Word-level timestamps are stored
- [ ] Transcript is searchable via full-text search
- [ ] Transcription times out after 30 minutes

---

### Phase 9: AI Insights Integration
**Goal**: Integrate OpenRouter API for template-based insight generation
**Duration**: 2-3 sessions
**TDD Focus**: Insight generation tests, template validation tests, JSON parsing tests

#### Tasks
1. **Create Insight Service**
   - InsightService class
   - Handle OpenRouter API calls
   - Use Claude 3.5 Sonnet model
   - Depends on: Phase 7
   - Complexity: Medium

2. **Implement insight job processor**
   - Claim insight_generation jobs from queue
   - Fetch transcript content
   - Fetch template system_prompt and insight_config
   - Depends on: Task 1, Phase 7
   - Complexity: Medium

3. **Build prompt for OpenRouter**
   - Combine system_prompt with transcript
   - Request structured JSON output per insight_config
   - Include formatting constraints
   - Depends on: Task 2
   - Complexity: Medium

4. **Call OpenRouter API**
   - Send prompt to Claude 3.5 Sonnet
   - Handle rate limiting (429)
   - Track token usage (prompt_tokens, completion_tokens)
   - Depends on: Task 3
   - Complexity: Medium

5. **Parse and validate response**
   - Parse JSON response
   - Validate against insight_config schema
   - Retry with stricter prompt if parsing fails
   - Depends on: Task 4
   - Complexity: High

6. **Store insight results**
   - Create/update insights record
   - Store content as JSONB
   - Store model_used and token counts
   - Depends on: Task 5
   - Complexity: Low

7. **Implement insights API endpoint**
   - POST /recordings/:id/insights
   - Validate transcription exists and is completed
   - Queue insight_generation job
   - Return job ID
   - Depends on: Task 2
   - Complexity: Low

8. **Build Insights UI**
   - "Generate Insights" button (after transcription)
   - Template selector dropdown
   - Status indicator
   - Token usage display
   - Depends on: Phase 4
   - Complexity: Medium

9. **Build Insight View Component**
   - Render structured insights per template
   - Meeting: summary, action_items, decisions, open_questions
   - Interview: background, skills, notable_answers, concerns, impression
   - Classroom: topic, key_concepts, examples, summary, study_questions
   - Brainstorm: ideas, themes, next_steps, parking_lot
   - General: summary, key_points, action_items
   - Depends on: Task 8
   - Complexity: Medium

10. **Handle insight generation retry**
    - Retry on JSON parse failure (max 3)
    - Retry on rate limit with exponential backoff
    - Show retry button on failure
    - Depends on: Task 5
    - Complexity: Medium

#### Acceptance Criteria
- [ ] User can select template before generating
- [ ] Insights generate with correct template structure
- [ ] Token usage is displayed
- [ ] Failed generation shows retry option
- [ ] Insights stored as JSONB
- [ ] Rate limiting handled gracefully

---

### Phase 10: Organization & Management
**Goal**: Implement pinning, soft delete, restore, export, and search
**Duration**: 2-3 sessions
**TDD Focus**: CRUD operation tests, soft delete lifecycle tests

#### Tasks
1. **Implement recording update endpoint**
   - PATCH /recordings/:id
   - Update title, template_id
   - Depends on: Phase 2
   - Complexity: Low

2. **Implement pin/unpin endpoints**
   - POST /recordings/:id/pin
   - DELETE /recordings/:id/pin
   - Set is_pinned=true/false, pinned_at
   - Depends on: Task 1
   - Complexity: Low

3. **Implement soft delete endpoint**
   - DELETE /recordings/:id
   - Set is_deleted=true, deleted_at=now()
   - Cancel any active jobs for recording
   - Depends on: Task 1
   - Complexity: Medium

4. **Implement restore endpoint**
   - POST /recordings/:id/restore
   - Set is_deleted=false, deleted_at=null
   - Only within 7-day window
   - Depends on: Task 3
   - Complexity: Low

5. **Implement list deleted recordings endpoint**
   - GET /recordings/deleted
   - Filter by is_deleted=true AND deleted_at > (now - 7 days)
   - Depends on: Task 3
   - Complexity: Low

6. **Implement auto-cleanup job**
   - Daily scheduled job (APScheduler)
   - Permanently delete recordings where deleted_at < (now - 7 days)
   - Delete from R2 storage
   - Depends on: Phase 7
   - Complexity: Medium

7. **Implement audio retention purge (30 days)**
   - Daily scheduled job (APScheduler)
   - Find recordings with an audio `file_key` where created_at < (now - 30 days)
   - Delete audio object from R2
   - Null out recording audio pointers/metadata as needed (e.g., file_key/file_size/mime_type)
   - Keep transcript + insights
   - Depends on: Phase 7
   - Complexity: Medium

7. **Implement full-text search**
   - GET /recordings?q=query
   - Search title and transcript content
   - Use PostgreSQL tsvector
   - Depends on: Phase 8
   - Complexity: Medium

8. **Implement export endpoint**
   - POST /recordings/:id/export
   - Support formats: TXT, PDF, Markdown, JSON
   - Include transcript and insights
   - Return download URL
   - Depends on: Phases 8, 9
   - Complexity: High

9. **Build Pin UI**
   - Pin/unpin button on recording card
   - Visual indicator for pinned items
   - Pinned section in sidebar
   - Depends on: Task 2
   - Complexity: Low

10. **Build deleted recordings view (wireframe-aligned)**
   - Expose deleted recordings via Status filter (no separate sidebar section required)
   - Restore button
   - Days remaining indicator
   - Depends on: Tasks 4, 5
   - Complexity: Medium

11. **Build Export UI**
    - Export button with format dropdown
    - Download progress indicator
    - Depends on: Task 8
    - Complexity: Medium

#### Acceptance Criteria
- [ ] User can set recording title
- [ ] User can pin recordings for quick access
- [ ] Pinned recordings appear in Pinned section
- [ ] User can unpin recordings
- [ ] Search finds text within transcripts
- [ ] User can export recordings in TXT format
- [ ] User can export recordings in PDF format
- [ ] User can export recordings in Markdown format
- [ ] User can export recordings in JSON format
- [ ] Soft delete marks a recording as deleted
- [ ] Deleted recordings are accessible via Status filter and can be restored
- [ ] Auto-cleanup removes 7-day-old deleted items
- [ ] Audio objects older than 30 days are purged; transcripts/insights remain accessible

---

### Phase 11: Templates API & Management
**Goal**: Expose templates API and ensure correct template selection flow
**Duration**: 1 session
**TDD Focus**: Template CRUD tests, template assignment tests

#### Tasks
1. **Implement templates list endpoint**
   - GET /templates
   - Return active templates sorted by sort_order
   - Depends on: Phase 2
   - Complexity: Low

2. **Build Template Selector Component**
   - Dropdown with template names
   - Template descriptions on hover
   - Default to 'general' if none selected
   - Depends on: Task 1
   - Complexity: Low

3. **Integrate template selection with recording**
   - Store template_id on recording creation
   - Update template when changed
   - Depends on: Task 2
   - Complexity: Low

4. **Build template-filtered views**
   - Sidebar links for each template category
   - Filter recording list by template_id
   - Show template badge on recordings
   - Depends on: Phase 4
   - Complexity: Medium

#### Acceptance Criteria
- [ ] Templates API returns all active templates
- [ ] User can select template when creating recording
- [ ] Default template is 'general'
- [ ] Sidebar filters by template category
- [ ] Template badge displayed on recordings

---

### Phase 12: Polish & Production Readiness
**Goal**: Performance optimization, error handling, testing, and deployment preparation
**Duration**: 2-3 sessions
**TDD Focus**: E2E tests, load tests, security tests

#### Tasks
1. **Implement comprehensive error handling**
   - Consistent error envelope in FastAPI
   - User-friendly error messages in UI
   - Error tracking with Sentry (optional)
   - Depends on: All phases
   - Complexity: Medium

2. **Implement rate limiting**
   - Per-user and per-IP throttles
   - Stricter limits on AI endpoints
   - Kong or FastAPI middleware
   - Depends on: Phase 9
   - Complexity: Medium

3. **Optimize database queries**
   - Add missing indexes
   - Optimize user-scoped queries (always filter by `user_id`)
   - Connection pooling
   - Depends on: Phase 2
   - Complexity: Medium

4. **Add structured logging**
   - JSON logging format
   - Request/response logging
   - Job execution logging
   - Depends on: All phases
   - Complexity: Low

5. **Write E2E tests (Playwright)**
   - Complete user flows
   - Error recovery scenarios
   - Cross-browser testing
   - Depends on: All phases
   - Complexity: High

5a. **BFF multi-client smoke tests**
   - Validate BFF API works for:
     - Web app
     - Browser extensions
     - Mobile apps
   - Focus: Bearer-token auth (no cookie assumptions), stable error envelope, pagination, idempotency
   - Depends on: Phases 3-11
   - Complexity: Medium

6. **Write security tests**
   - Authorization bypass attempts (cross-user access)
   - JWT manipulation
   - Presigned URL abuse
   - Input sanitization
   - Depends on: Phases 2, 3
   - Complexity: High

6a. **Write BFF contract tests**
   - Verify standard error envelope across endpoints
   - Verify cursor pagination contract across list endpoints
   - Verify `Idempotency-Key` behavior across retry-safe write endpoints
   - Depends on: Phases 6-11
   - Complexity: Medium

7. **Performance testing**
   - Load test with 100 concurrent users
   - Verify p95 < 200ms for API
   - Job queue throughput
   - Depends on: All phases
   - Complexity: Medium

8. **Documentation**
   - API documentation (OpenAPI/Swagger)
   - Deployment guide
   - Environment variable reference
   - Depends on: All phases
   - Complexity: Medium

9. **Production deployment configuration**
   - Docker production builds
   - Environment variable validation
   - Health check endpoints
   - Depends on: All phases
   - Complexity: Medium

#### Acceptance Criteria
- [ ] All E2E tests pass
- [ ] Security tests verify user data isolation via API authorization
- [ ] API p95 < 200ms
- [ ] System handles 100 concurrent users
- [ ] Comprehensive error messages
- [ ] Rate limiting active on AI endpoints
- [ ] Structured logging enabled
- [ ] API documentation available

---

## Wireframes Alignment (BFF-first)

All UI implementation should follow the HTML wireframes under `wireframes/`.

- Dashboard: sidebar template categories + pinned + settings; top search + New Recording CTA; filter chips and sort
- Recording flow: "Upload & Process" primary CTA after recording
- Recording detail: tabs (Transcript / Insights), export dropdown (PDF/Markdown/JSON/TXT)
- Settings: profile + preferences (theme, default template, transcription language, auto-insights)

---

## Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Faster-Whisper timeout on long audio | Medium | Medium | 30-minute timeout, chunking for files >1hr |
| OpenRouter rate limiting | Medium | Medium | Exponential backoff, queue throttling |
| Multipart upload complexity | Medium | Medium | Keep parts simple, store ETags, retry failed parts |
| User-scoped query performance | Low | High | Add indexes, test at scale, profile slow queries |
| IndexedDB storage limits | Low | Medium | Check quota, warn user, prioritize recent chunks |
| Browser MediaRecorder compatibility | Low | Medium | Feature detection, fallback messaging |
| R2 presigned URL expiry during long operations | Low | Low | Refresh URLs proactively |
| Worker crash losing jobs | Low | High | Heartbeat timeout, stale job recovery |

---

## Success Criteria

- [ ] All 12 phases completed with passing tests
- [ ] 100% user data isolation verified via API authorization tests
- [ ] Complete user flow: signup → record → transcribe → insights
- [ ] Resumable uploads work across network interruptions
- [ ] Job queue handles failures with retry and recovery
- [ ] Polling status updates work reliably (≤ 5s)
- [ ] Soft delete with 7-day recovery works correctly
- [ ] Search finds content across all user recordings
- [ ] Export produces valid TXT, PDF, Markdown, JSON files
- [ ] System handles 100 concurrent users
- [ ] API p95 response time < 200ms

---

## Open Decisions

1. **Whisper model selection**: Start with `base` model for speed; add user toggle for `large-v3` in future
2. **Auto-transcribe toggle**: Defer to post-v2; default OFF, all transcription user-initiated
3. **Kong API Gateway**: Optional for v2; start with direct routing, add Kong for production
4. **Search backend**: PostgreSQL full-text search (tsvector) first; evaluate dedicated search (Meilisearch/Typesense) post-launch
5. **Offline support**: Defer to post-v2; IndexedDB backup provides partial resilience
6. **Sharing**: Not in v2 scope; single-user only
7. **Email notifications**: Defer to post-v2; in-app status updates only

---

## Dependency Graph

```
Phase 1 (Infrastructure)
    │
    ├──► Phase 2 (Database Schema)
    │       │
    │       ├──► Phase 3 (Authentication)
    │       │       │
    │       │       └──► Phase 4 (Landing & Dashboard UI)
    │       │               │
    │       │               ├──► Phase 5 (Recording)
    │       │               │       │
    │       │               │       └──► Phase 6 (Upload)
    │       │               │               │
    │       │               │               └──► Phase 7 (Job Queue)
    │       │               │                       │
    │       │               │                       ├──► Phase 8 (Transcription)
    │       │               │                       │       │
    │       │               │                       │       └──► Phase 9 (Insights)
    │       │               │                       │               │
    │       │               │                       │               └──► Phase 10 (Organization)
    │       │               │                       │                       │
    │       │               │                       │                       └──► Phase 11 (Templates)
    │       │               │                       │                               │
    │       │               │                       │                               └──► Phase 12 (Polish)
    │       │               │                       │
    │       │               │                       └──► Phase 10 (parallel after Phase 7)
    │       │               │
    │       │               └──► Phase 11 (can start after Phase 4)
    │       │
   │       └──► Phase 7 (requires Phase 2 for job_queue)
    │
    └──► Phase 5 (requires Phase 1 for MediaRecorder testing)
```

---

## Session Estimates

| Phase | Estimated Sessions | Cumulative |
|-------|-------------------|------------|
| Phase 1: Infrastructure | 1-2 | 1-2 |
| Phase 2: Database Schema | 1-2 | 2-4 |
| Phase 3: Authentication | 1-2 | 3-6 |
| Phase 4: Landing & Dashboard | 2-3 | 5-9 |
| Phase 5: Recording | 2-3 | 7-12 |
| Phase 6: Upload | 2-3 | 9-15 |
| Phase 7: Job Queue | 2-3 | 11-18 |
| Phase 8: Transcription | 2-3 | 13-21 |
| Phase 9: Insights | 2-3 | 15-24 |
| Phase 10: Organization | 2-3 | 17-27 |
| Phase 11: Templates | 1 | 18-28 |
| Phase 12: Polish | 2-3 | 20-31 |

**Total Estimated Sessions: 20-31 sessions**

---

## Next Step

Run `/speckit.tasks` to convert this plan into actionable tasks with TDD requirements.
