"""Initial schema with enums and core tables

Revision ID: 001
Revises: 
Create Date: 2026-01-04 22:46:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum types using DO block to check if they exist first
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE recording_status AS ENUM ('recording', 'paused', 'stopping', 'uploading', 'uploaded', 'stopped', 'failed');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE transcription_status AS ENUM ('queued', 'processing', 'completed', 'failed', 'cancelled');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE insight_status AS ENUM ('queued', 'processing', 'completed', 'failed', 'cancelled');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE job_process AS ENUM ('capture', 'transcription', 'insight_generation');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE job_status AS ENUM ('pending', 'processing', 'completed', 'failed', 'cancelled');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE theme_preference AS ENUM ('light', 'dark', 'system');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    # Create templates table
    op.execute("""
        CREATE TABLE IF NOT EXISTS templates (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            code VARCHAR NOT NULL UNIQUE,
            name VARCHAR NOT NULL,
            description VARCHAR,
            system_prompt VARCHAR NOT NULL,
            insight_config JSONB NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT true,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
        )
    """)
    
    # Create recordings table
    op.execute("""
        CREATE TABLE IF NOT EXISTS recordings (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL,
            template_id UUID REFERENCES templates(id),
            file_key VARCHAR,
            title VARCHAR NOT NULL,
            duration_ms BIGINT,
            file_size BIGINT,
            mime_type VARCHAR,
            recording_location VARCHAR,
            multipart_upload_id VARCHAR,
            status recording_status NOT NULL,
            error_message VARCHAR,
            is_deleted BOOLEAN NOT NULL DEFAULT false,
            deleted_at TIMESTAMP WITH TIME ZONE,
            is_pinned BOOLEAN NOT NULL DEFAULT false,
            pinned_at TIMESTAMP WITH TIME ZONE,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            CONSTRAINT fk_recordings_user FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_recordings_user_created_at ON recordings(user_id, created_at DESC)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_recordings_deleted_at ON recordings(is_deleted, deleted_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_recordings_user_template ON recordings(user_id, template_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_recordings_user_pinned ON recordings(user_id, is_pinned)")
    
    # Create transcriptions table
    op.execute("""
        CREATE TABLE IF NOT EXISTS transcriptions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            content VARCHAR NOT NULL,
            language VARCHAR,
            confidence_score NUMERIC(4,3),
            segments JSONB,
            word_count INTEGER,
            status transcription_status NOT NULL,
            error_message VARCHAR,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            user_id UUID NOT NULL,
            recording_id UUID NOT NULL UNIQUE REFERENCES recordings(id) ON DELETE CASCADE,
            content_tsv TSVECTOR,
            CONSTRAINT fk_transcriptions_user FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_transcriptions_content_tsv ON transcriptions USING gin(content_tsv)")
    
    # Create insights table
    op.execute("""
        CREATE TABLE IF NOT EXISTS insights (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            content JSONB NOT NULL,
            model_used VARCHAR,
            prompt_tokens INTEGER,
            completion_tokens INTEGER,
            status insight_status NOT NULL,
            error_message VARCHAR,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            user_id UUID NOT NULL,
            recording_id UUID NOT NULL UNIQUE REFERENCES recordings(id) ON DELETE CASCADE,
            CONSTRAINT fk_insights_user FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE
        )
    """)
    
    # Create job_queue table
    op.execute("""
        CREATE TABLE IF NOT EXISTS job_queue (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL,
            recording_id UUID NOT NULL REFERENCES recordings(id) ON DELETE CASCADE,
            job_type job_process NOT NULL,
            status job_status NOT NULL DEFAULT 'pending',
            attempts INTEGER NOT NULL DEFAULT 0,
            max_attempts INTEGER NOT NULL DEFAULT 3,
            next_retry_at TIMESTAMP WITH TIME ZONE,
            error_code VARCHAR,
            error_details JSONB,
            started_at TIMESTAMP WITH TIME ZONE,
            completed_at TIMESTAMP WITH TIME ZONE,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            CONSTRAINT fk_job_queue_user FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_job_queue_pending ON job_queue(status, next_retry_at, created_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_job_queue_recording_job_type ON job_queue(recording_id, job_type)")
    
    # Create user_preferences table
    op.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            user_id UUID PRIMARY KEY,
            full_name VARCHAR,
            avatar_url VARCHAR,
            default_template_id UUID REFERENCES templates(id),
            preferred_ai_model VARCHAR,
            transcription_language VARCHAR,
            theme theme_preference NOT NULL DEFAULT 'system',
            auto_generate_insights BOOLEAN NOT NULL DEFAULT true,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            CONSTRAINT fk_user_preferences_user FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE
        )
    """)
    
    # Create idempotency_keys table
    op.execute("""
        CREATE TABLE IF NOT EXISTS idempotency_keys (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL,
            idempotency_key VARCHAR NOT NULL,
            request_method VARCHAR NOT NULL,
            request_path VARCHAR NOT NULL,
            request_hash VARCHAR NOT NULL,
            response_status INTEGER NOT NULL,
            response_body JSONB NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
            CONSTRAINT fk_idempotency_keys_user FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE,
            UNIQUE(user_id, idempotency_key)
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_idempotency_keys_user_created_at ON idempotency_keys(user_id, created_at DESC)")


def downgrade() -> None:
    # Drop tables in reverse order (respecting foreign keys)
    op.execute("DROP TABLE IF EXISTS idempotency_keys CASCADE")
    op.execute("DROP TABLE IF EXISTS user_preferences CASCADE")
    op.execute("DROP TABLE IF EXISTS job_queue CASCADE")
    op.execute("DROP TABLE IF EXISTS insights CASCADE")
    op.execute("DROP TABLE IF EXISTS transcriptions CASCADE")
    op.execute("DROP TABLE IF EXISTS recordings CASCADE")
    op.execute("DROP TABLE IF EXISTS templates CASCADE")
    
    # Drop enum types
    op.execute('DROP TYPE IF EXISTS theme_preference CASCADE')
    op.execute('DROP TYPE IF EXISTS job_status CASCADE')
    op.execute('DROP TYPE IF EXISTS job_process CASCADE')
    op.execute('DROP TYPE IF EXISTS insight_status CASCADE')
    op.execute('DROP TYPE IF EXISTS transcription_status CASCADE')
    op.execute('DROP TYPE IF EXISTS recording_status CASCADE')
