import asyncio
import signal
import logging
from uuid import UUID
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiohttp import web
from app.config import settings
from app.db.session import AsyncSessionLocal
from app.db.models import Job, JobProcess, Recording, Transcription, Insight, Template
from app.api.enums import JobStatus
from app.services.transcription import transcription_service
from app.services.insights import insights_service
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global scheduler
scheduler = AsyncIOScheduler()
shutdown_event = asyncio.Event()
app = web.Application()


async def process_jobs():
    """
    Main job processing loop - polls for pending jobs
    """
    logger.info("Job processor started")
    
    while not shutdown_event.is_set():
        try:
            async with AsyncSessionLocal() as session:
                # Find pending jobs that are ready to run using SQLAlchemy models
                result = await session.execute(
                    select(Job)
                    .where(Job.status == JobStatus.PENDING)
                    .where(Job.next_retry_at.is_(None) | (Job.next_retry_at <= text("NOW()")))
                    .order_by(Job.created_at.asc())
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
                job = result.scalar_one_or_none()
                
                if job:
                    logger.info(f"Processing job {job.id} of type {job.process}")
                    
                    # Mark job as processing
                    job.status = JobStatus.PROCESSING
                    job.started_at = text("NOW()")
                    await session.commit()
                    
                    # Process job based on type
                    try:
                        if job.process == JobProcess.TRANSCRIPTION:
                            await process_transcription_job(session, job)
                        elif job.process == JobProcess.INSIGHTS:
                            await process_insight_job(session, job)
                        else:
                            logger.warning(f"Unknown job type: {job.process}")
                            await mark_job_failed(session, job.id, "Unknown job type")
                    except Exception as e:
                        logger.error(f"Job {job.id} failed: {e}", exc_info=True)
                        await mark_job_failed(session, job.id, str(e))
                else:
                    # No jobs to process, wait for poll interval
                    await asyncio.sleep(settings.worker_poll_interval_seconds)
                    
        except Exception as e:
            logger.error(f"Error in job processing loop: {e}", exc_info=True)
            await asyncio.sleep(settings.worker_poll_interval_seconds)


async def process_transcription_job(session: AsyncSession, job: Job):
    """
    Process a transcription job.

    Downloads audio from R2, transcribes using Whisper, and stores results.
    """
    logger.info(f"Processing transcription job {job.id}")
    
    try:
        # Fetch recording and transcription
        result = await session.execute(
            select(Recording, Transcription)
            .join(Transcription, Recording.id == Transcription.recording_id)
            .where(Recording.id == job.recording_id)
        )
        recording_transcription = result.first()
        
        if not recording_transcription:
            raise ValueError(f"Recording {job.recording_id} not found")
        
        recording, transcription = recording_transcription
        
        # Update transcription status
        transcription.status = "processing"
        await session.commit()
        
        # Generate presigned URL for R2 audio
        from app.api.uploads import get_s3_client
        s3_client = get_s3_client()
        
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': settings.r2_bucket_name,
                'Key': recording.file_key,
            },
            ExpiresIn=3600  # 1 hour
        )
        
        # Call Whisper service
        result = await transcription_service.transcribe(
            audio_url=presigned_url,
            language_code=transcription.language_code,
        )
        
        # Store transcription results
        transcription.content = result["text"]
        transcription.segments = result["segments"]
        transcription.language_code = result["language"]
        transcription.duration_ms = int(result["duration"] * 1000) if result["duration"] else recording.duration_ms
        transcription.word_count = len(result["text"].split())
        transcription.status = "completed"
        
        # Update recording status
        recording.status = "transcribed"
        
        # Update tsvector for full-text search
        await session.execute(
            text("""
                UPDATE transcriptions
                SET content_tsv = to_tsvector('english', content)
                WHERE id = :transcription_id
            """),
            {"transcription_id": transcription.id}
        )
        
        await session.commit()
        logger.info(f"Transcription job {job.id} completed successfully")
        
    except Exception as e:
        logger.error(f"Transcription job {job.id} failed: {e}", exc_info=True)
        # Update transcription status to failed
        result = await session.execute(
            select(Transcription).where(Transcription.recording_id == job.recording_id)
        )
        transcription = result.scalar_one_or_none()
        if transcription:
            transcription.status = "failed"
        await session.commit()
        raise


async def process_insight_job(session: AsyncSession, job: Job):
    """
    Process an insight generation job.

    Fetches transcript, calls OpenRouter API, and stores insights.
    """
    logger.info(f"Processing insight job {job.id}")
    
    try:
        # Fetch recording, transcription, and insight
        result = await session.execute(
            select(Recording, Transcription, Insight, Template)
            .join(Transcription, Recording.id == Transcription.recording_id)
            .outerjoin(Insight, Recording.id == Insight.recording_id)
            .outerjoin(Template, Recording.template_code == Template.code)
            .where(Recording.id == job.recording_id)
        )
        data = result.first()
        
        if not data:
            raise ValueError(f"Recording {job.recording_id} not found")
        
        recording, transcription, insight, template = data
        
        # Update insight status
        insight.status = "processing"
        await session.commit()
        
        # Get template info
        system_prompt = template.system_prompt if template else None
        insight_config = template.insight_config if template else None
        
        # Call OpenRouter API
        insights_result = await insights_service.generate_insights(
            transcript_text=transcription.content,
            template_code=recording.template_code,
            system_prompt=system_prompt,
            insight_config=insight_config,
        )
        
        # Store insights
        insight.content = insights_result.get("content", {})
        insight.summary = insights_result.get("summary", "")
        insight.key_points = insights_result.get("key_points", [])
        insight.action_items = insights_result.get("action_items", [])
        insight.tags = insights_result.get("tags", [])
        insight.status = "completed"
        
        # Update recording status
        recording.status = "completed"
        
        await session.commit()
        logger.info(f"Insight job {job.id} completed successfully")
        
    except Exception as e:
        logger.error(f"Insight job {job.id} failed: {e}", exc_info=True)
        # Update insight status to failed
        result = await session.execute(
            select(Insight).where(Insight.recording_id == job.recording_id)
        )
        insight = result.scalar_one_or_none()
        if insight:
            insight.status = "failed"
        await session.commit()
        raise


async def mark_job_completed(session, job_id):
    """Mark a job as completed"""
    await session.execute(
        text("""
            UPDATE job_queue
            SET status = 'completed',
                completed_at = NOW()
            WHERE id = :job_id
        """),
        {"job_id": job_id}
    )
    await session.commit()
    logger.info(f"Job {job_id} completed")


async def mark_job_failed(session, job_id, error_message):
    """Mark a job as failed with retry logic"""
    await session.execute(
        text("""
            UPDATE job_queue
            SET 
                status = CASE 
                    WHEN attempts >= max_attempts THEN 'failed'
                    ELSE 'pending'
                END,
                attempts = attempts + 1,
                next_retry_at = CASE 
                    WHEN attempts >= max_attempts THEN NULL
                    ELSE NOW() + (attempts * 5 || ' seconds')::interval
                END,
                error_code = 'PROCESSING_ERROR',
                error_details = :error_details::jsonb
            WHERE id = :job_id
        """),
        {"job_id": job_id, "error_details": {"message": error_message}}
    )
    await session.commit()
    logger.info(f"Job {job_id} failed: {error_message}")


async def cleanup_stale_jobs():
    """
    Scheduled job to recover stale jobs (no heartbeat for >5 minutes)
    """
    logger.info("Running stale job cleanup")
    async with AsyncSessionLocal() as session:
        await session.execute(
            update(Job)
            .where(Job.status == JobStatus.PROCESSING)
            .where(Job.started_at < text("NOW() - INTERVAL '5 minutes'"))
            .values(status=JobStatus.PENDING, attempts=0, started_at=None)
        )
        await session.commit()
        logger.info("Stale job cleanup completed")


async def cleanup_soft_deleted_recordings():
    """
    Scheduled job to permanently delete recordings older than 7 days
    """
    logger.info("Running soft-delete cleanup")
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Recording.id)
            .where(Recording.is_deleted == True)
            .where(Recording.deleted_at < text("NOW() - INTERVAL '7 days'"))
        )
        recording_ids = [row[0] for row in result.fetchall()]
        
        if recording_ids:
            # Delete associated records (cascade should handle this, but explicit is safer)
            await session.execute(
                text("DELETE FROM insights WHERE recording_id = ANY(:ids)"),
                {"ids": recording_ids}
            )
            await session.execute(
                text("DELETE FROM transcriptions WHERE recording_id = ANY(:ids)"),
                {"ids": recording_ids}
            )
            await session.execute(
                text("DELETE FROM jobs WHERE recording_id = ANY(:ids)"),
                {"ids": recording_ids}
            )
            
            # Delete recordings
            await session.execute(
                text("DELETE FROM recordings WHERE id = ANY(:ids)"),
                {"ids": recording_ids}
            )
            
            await session.commit()
            logger.info(f"Deleted {len(recording_ids)} soft-deleted recordings")
        else:
            logger.info("No soft-deleted recordings to clean up")


async def cleanup_old_audio():
    """
    Scheduled job to purge audio files older than 30 days
    """
    logger.info("Running audio retention cleanup")
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Recording.id)
            .where(Recording.created_at < text("NOW() - INTERVAL '30 days'"))
            .where(Recording.file_key.isnot(None))
        )
        recording_ids = [row[0] for row in result.fetchall()]
        
        if recording_ids:
            await session.execute(
                update(Recording)
                .where(Recording.id.in_(recording_ids))
                .values(file_key=None, file_size=None, mime_type=None)
            )
            await session.commit()
            logger.info(f"Purged audio for {len(recording_ids)} recordings")
        else:
            logger.info("No old audio files to purge")


async def health_check(request):
    """Health check endpoint"""
    return web.Response(text="OK", status=200)


def handle_shutdown(signum, frame):
    """Handle shutdown signals"""
    logger.info("Shutting down worker...")
    shutdown_event.set()
    scheduler.shutdown(wait=False)


async def start_background_tasks(app):
    """Start background tasks when app starts"""
    app['job_processor'] = asyncio.create_task(process_jobs())
    logger.info("Background job processor started")


async def cleanup_background_tasks(app):
    """Cleanup background tasks when app shuts down"""
    shutdown_event.set()
    if 'job_processor' in app:
        app['job_processor'].cancel()
        try:
            await app['job_processor']
        except asyncio.CancelledError:
            pass
    scheduler.shutdown()
    logger.info("Worker stopped")


async def main():
    """Main entry point"""
    logger.info("Starting OmniScribe Worker")
    
    # Register signal handlers
    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)
    
    # Add health check route
    app.router.add_get('/health', health_check)
    
    # Add scheduled jobs
    scheduler.add_job(cleanup_stale_jobs, 'interval', minutes=5, id='cleanup_stale')
    scheduler.add_job(cleanup_soft_deleted_recordings, 'interval', hours=24, id='cleanup_soft_deleted')
    scheduler.add_job(cleanup_old_audio, 'interval', hours=24, id='cleanup_audio')
    
    # Start scheduler
    scheduler.start()
    logger.info("Scheduler started")
    
    # Setup background tasks
    app.on_startup.append(start_background_tasks)
    app.on_cleanup.append(cleanup_background_tasks)
    
    # Start web server
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8000)
    await site.start()
    logger.info("Health check server started on port 8000")
    
    # Keep running until shutdown
    try:
        while not shutdown_event.is_set():
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        logger.info("Job processing cancelled")
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
