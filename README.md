# OmniScribe v2

A privacy-focused voice recording application with AI transcription and insights.

## Overview

OmniScribe v2 is a self-hosted, Docker-first application that allows users to record or upload audio, transcribe it using self-hosted Faster-Whisper, and generate template-based AI insights using OpenRouter API.

## Architecture

- **Frontend**: Next.js 14 (App Router) with TypeScript, Zustand, shadcn/ui, Tailwind CSS
- **Backend**: FastAPI (Python 3.11+) with SQLAlchemy, Alembic, APScheduler
- **Database**: PostgreSQL 15+ (self-hosted)
- **Auth**: Supabase GoTrue (self-hosted JWT issuer)
- **Storage**: Cloudflare R2 (S3-compatible)
- **Transcription**: Faster-Whisper (self-hosted)
- **AI Insights**: OpenRouter API (Claude 3.5 Sonnet)
- **Proxy**: Traefik for local development

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Node.js 18+

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd omniscribe-kilocode
```

2. Create environment file:
```bash
cp .env.example .env
```

3. Edit `.env` with your configuration:
   - Set up PostgreSQL credentials
   - Configure GoTrue JWT secret
   - Add R2 (Cloudflare) credentials
   - Add OpenRouter API key
   - Configure SMTP for password reset (optional)

4. Start all services:
```bash
docker compose up -d
```

5. Run database migrations:
```bash
docker compose exec backend alembic upgrade head
```

### Local Development

Once running, access the application at:

- Frontend: http://omniscribe.localhost
- Backend API: http://api.omniscribe.localhost
- Auth (GoTrue): http://auth.omniscribe.localhost
- API Docs: http://api.omniscribe.localhost/docs

## Project Structure

```
omniscribe-kilocode/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── main.py          # FastAPI app entry point
│   │   ├── config.py        # Application settings
│   │   ├── errors.py        # Error handling
│   │   ├── auth/            # Authentication logic
│   │   ├── db/              # Database session
│   │   └── api/             # API routes (to be implemented)
│   ├── alembic/            # Database migrations
│   ├── requirements.txt
│   └── Dockerfile
├── worker/                  # Background job processor
│   ├── main.py              # Worker entry point
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                # Next.js application (to be implemented)
├── docker/                  # Docker configuration
│   ├── traefik/
│   │   └── dynamic.yml    # Traefik dynamic config
│   └── postgres/
│       └── init.sql        # PostgreSQL init script
├── docker-compose.yml         # Service orchestration
├── .env.example             # Environment variables template
├── spec.md                  # API specification
├── plan.md                  # Implementation plan
└── plan_tasks.md            # Task breakdown
```

## Key Features

### v1 Scope

- ✅ Landing page
- ✅ Sign up + sign in (email/password + Google OAuth)
- ✅ Settings page (BFF-compatible)
- ✅ System templates (Meeting, Interview, Classroom, Brainstorm, General)
- ✅ Recording + upload
- ✅ Recording detail (transcript + insights)
- ✅ Transcription (Faster-Whisper)
- ✅ AI insights (OpenRouter API)
- ✅ Search (PostgreSQL full-text search)
- ✅ Export (TXT, PDF, Markdown, JSON)
- ✅ Soft delete with 7-day recovery
- ✅ Audio retention purge (30 days)

### Policies

- **Audio Retention**: Audio files are retained for 30 days, then automatically purged. Transcripts and insights remain available.
- **Soft Delete**: Deleted recordings can be restored within 7 days. After 7 days, they are permanently deleted.
- **User Isolation**: All API queries are scoped to the authenticated user. No DB RLS is used.
- **Idempotency**: Retry-safe write endpoints support `Idempotency-Key` header.
- **Job Cancellation**: Jobs in `pending` or `processing` can be cancelled. Partial outputs are deleted.

## API Documentation

The API follows the specification in [`spec.md`](spec.md). Key endpoints:

### Recordings
- `POST /recordings` - Create recording metadata
- `GET /recordings` - List recordings (with filters, search, pagination)
- `GET /recordings/:id` - Get recording details
- `PATCH /recordings/:id` - Update recording
- `DELETE /recordings/:id` - Soft delete recording
- `POST /recordings/:id/restore` - Restore deleted recording
- `POST /recordings/:id/pin` - Pin recording
- `DELETE /recordings/:id/pin` - Unpin recording
- `POST /recordings/:id/transcribe` - Start transcription job
- `POST /recordings/:id/insights` - Generate insights

### Uploads
- `POST /uploads/multipart` - Initiate multipart upload
- `POST /uploads/multipart/:upload_id/parts` - Get presigned URLs for parts
- `POST /uploads/multipart/:upload_id/complete` - Complete upload
- `POST /uploads/multipart/:upload_id/abort` - Abort upload

### Jobs
- `GET /jobs` - List jobs (with filters, pagination)
- `POST /jobs/:id/cancel` - Cancel a job

### Templates
- `GET /templates` - List available templates

### Settings
- `GET /settings` - Get user preferences
- `PATCH /settings` - Update user preferences

## Authentication

All protected endpoints require:

```
Authorization: Bearer <access_token>
```

The API uses remote-first verification:
1. Primary: Call GoTrue `/auth/v1/user` to verify token
2. Fallback: Verify JWT locally using GoTrue JWKS endpoint

## Development

### Running Tests

```bash
# Backend tests
docker compose exec backend pytest

# Worker tests
docker compose exec worker pytest
```

### Database Migrations

```bash
# Create new migration
docker compose exec backend alembic revision --autogenerate -m "description"

# Apply migrations
docker compose exec backend alembic upgrade head

# Rollback migration
docker compose exec backend alembic downgrade -1
```

### Viewing Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f worker
docker compose logs -f frontend
```

## Deployment

### Production Considerations

1. **Security**:
   - Change all default passwords and secrets
   - Use strong JWT secrets (32+ characters)
   - Configure proper CORS origins
   - Enable HTTPS in production

2. **Storage**:
   - Set up Cloudflare R2 bucket
   - Configure proper lifecycle policies
   - Monitor storage usage

3. **Database**:
   - Use managed PostgreSQL service (e.g., AWS RDS, Google Cloud SQL)
   - Configure backups
   - Monitor performance

4. **Scaling**:
   - Backend: Use multiple instances with load balancer
   - Worker: Scale horizontally based on job queue size
   - Frontend: Deploy to Vercel, Netlify, or similar

## Troubleshooting

### Common Issues

**Services not starting**:
- Check Docker logs: `docker compose logs`
- Verify `.env` file is properly configured
- Ensure ports 80, 5432, 3000, 8000, 9999 are available

**Database connection errors**:
- Verify PostgreSQL is healthy: `docker compose ps`
- Check DATABASE_URL in `.env`
- Ensure migrations are applied: `docker compose exec backend alembic current`

**Authentication failures**:
- Verify GoTrue is running: `curl http://auth.omniscribe.localhost/auth/v1/health`
- Check JWT_SECRET matches between GoTrue and Backend
- Ensure token is not expired (60 min lifetime)

**Jobs not processing**:
- Check worker logs: `docker compose logs worker`
- Verify worker can connect to database
- Ensure job_queue table has pending jobs

## Contributing

This project follows the implementation plan in [`plan.md`](plan.md) and task breakdown in [`plan_tasks.md`](plan_tasks.md).

## License

[Specify your license here]

## Support

For issues and questions, please refer to the project documentation or create an issue in the repository.
