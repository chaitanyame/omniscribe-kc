"""
Export API endpoints.

This module provides endpoints for exporting recordings in various formats.
"""

from typing import Literal
from uuid import UUID
from datetime import datetime
import json

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.auth.deps import get_current_user_id
from app.db.models import Recording, Transcription, Insight
from app.db.scoped_query import ensure_user_ownership
from app.db.session import AsyncSessionLocal
from sqlalchemy import select

router = APIRouter()


# Export formats
ExportFormat = Literal["txt", "pdf", "markdown", "json"]


# Request/Response Models


class ExportRequest(BaseModel):
    """Export request model."""

    format: ExportFormat = Field(
        description="Export format: txt, pdf, markdown, or json"
    )
    include_insights: bool = Field(
        default=True,
        description="Whether to include AI-generated insights"
    )
    include_metadata: bool = Field(
        default=True,
        description="Whether to include recording metadata"
    )


# Helper functions


def format_timestamp(dt: datetime) -> str:
    """Format datetime for export."""
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def export_to_txt(recording: Recording, transcription: Transcription, insight: Insight | None) -> str:
    """Export recording to plain text format."""
    lines = []
    
    if insight and insight.summary:
        lines.append("=" * 60)
        lines.append("OMNISCRIBE RECORDING EXPORT")
        lines.append("=" * 60)
        lines.append("")
        lines.append(f"Title: {recording.title}")
        lines.append(f"Template: {recording.template_code}")
        lines.append(f"Date: {format_timestamp(recording.created_at)}")
        lines.append(f"Duration: {recording.duration_ms / 1000:.1f} seconds")
        lines.append("")
        lines.append("-" * 60)
        lines.append("SUMMARY")
        lines.append("-" * 60)
        lines.append(insight.summary)
        lines.append("")
    
    lines.append("-" * 60)
    lines.append("TRANSCRIPT")
    lines.append("-" * 60)
    lines.append("")
    lines.append(transcription.content)
    lines.append("")
    
    if insight:
        if insight.key_points:
            lines.append("-" * 60)
            lines.append("KEY POINTS")
            lines.append("-" * 60)
            lines.append("")
            for i, point in enumerate(insight.key_points, 1):
                lines.append(f"{i}. {point}")
            lines.append("")
        
        if insight.action_items:
            lines.append("-" * 60)
            lines.append("ACTION ITEMS")
            lines.append("-" * 60)
            lines.append("")
            for i, item in enumerate(insight.action_items, 1):
                lines.append(f"{i}. {item}")
            lines.append("")
        
        if insight.tags:
            lines.append("-" * 60)
            lines.append("TAGS")
            lines.append("-" * 60)
            lines.append("")
            lines.append(", ".join(insight.tags))
            lines.append("")
    
    lines.append("=" * 60)
    lines.append(f"Exported: {format_timestamp(datetime.utcnow())}")
    lines.append("=" * 60)
    
    return "\n".join(lines)


def export_to_markdown(recording: Recording, transcription: Transcription, insight: Insight | None) -> str:
    """Export recording to Markdown format."""
    lines = []
    
    lines.append("# OmniScribe Recording Export\n")
    
    lines.append("## Metadata\n")
    lines.append(f"- **Title:** {recording.title}")
    lines.append(f"- **Template:** {recording.template_code}")
    lines.append(f"- **Date:** {format_timestamp(recording.created_at)}")
    lines.append(f"- **Duration:** {recording.duration_ms / 1000:.1f} seconds")
    lines.append(f"- **Language:** {transcription.language_code}")
    lines.append("")
    
    if insight and insight.summary:
        lines.append("## Summary\n")
        lines.append(insight.summary)
        lines.append("")
    
    lines.append("## Transcript\n")
    lines.append(transcription.content)
    lines.append("")
    
    if insight:
        if insight.key_points:
            lines.append("## Key Points\n")
            for point in insight.key_points:
                lines.append(f"- {point}")
            lines.append("")
        
        if insight.action_items:
            lines.append("## Action Items\n")
            for item in insight.action_items:
                lines.append(f"- {item}")
            lines.append("")
        
        if insight.tags:
            tags = " ".join(f"`{tag}`" for tag in insight.tags)
            lines.append("## Tags\n")
            lines.append(tags)
            lines.append("")
    
    lines.append("---\n")
    lines.append(f"*Exported: {format_timestamp(datetime.utcnow())}*")
    
    return "\n".join(lines)


def export_to_json(recording: Recording, transcription: Transcription, insight: Insight | None) -> str:
    """Export recording to JSON format."""
    data = {
        "recording": {
            "id": str(recording.id),
            "title": recording.title,
            "template_code": recording.template_code,
            "status": recording.status,
            "duration_ms": recording.duration_ms,
            "created_at": recording.created_at.isoformat(),
            "updated_at": recording.updated_at.isoformat(),
        },
        "transcription": {
            "id": str(transcription.id),
            "status": transcription.status,
            "language_code": transcription.language_code,
            "content": transcription.content,
            "segments": transcription.segments,
            "word_count": transcription.word_count,
            "duration_ms": transcription.duration_ms,
            "created_at": transcription.created_at.isoformat(),
            "updated_at": transcription.updated_at.isoformat(),
        },
    }
    
    if insight:
        data["insight"] = {
            "id": str(insight.id),
            "template_code": insight.template_code,
            "status": insight.status,
            "summary": insight.summary,
            "key_points": insight.key_points,
            "action_items": insight.action_items,
            "tags": insight.tags,
            "content": insight.content,
            "created_at": insight.created_at.isoformat(),
            "updated_at": insight.updated_at.isoformat(),
        }
    else:
        data["insight"] = None
    
    data["exported_at"] = datetime.utcnow().isoformat()
    
    return json.dumps(data, indent=2)


def export_to_pdf(recording: Recording, transcription: Transcription, insight: Insight | None) -> bytes:
    """Export recording to PDF format using reportlab."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, PageBreak
    from reportlab.lib.enums import TA_LEFT
    import io
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=18,
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=TA_LEFT,
    )
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=12,
        alignment=TA_LEFT,
    )
    normal_style = styles['BodyText']
    normal_style.leading = 14
    
    story = []
    
    # Title
    story.append(Paragraph("OmniScribe Recording Export", title_style))
    story.append(Spacer(1, 12))
    
    # Metadata
    story.append(Paragraph("Metadata", heading_style))
    metadata = f"""
    Title: {recording.title}<br/>
    Template: {recording.template_code}<br/>
    Date: {format_timestamp(recording.created_at)}<br/>
    Duration: {recording.duration_ms / 1000:.1f} seconds<br/>
    Language: {transcription.language_code}
    """
    story.append(Paragraph(metadata, normal_style))
    story.append(Spacer(1, 12))
    
    if insight and insight.summary:
        story.append(Paragraph("Summary", heading_style))
        story.append(Paragraph(insight.summary, normal_style))
        story.append(Spacer(1, 12))
    
    # Transcript
    story.append(Paragraph("Transcript", heading_style))
    # Escape HTML entities for PDF
    transcript_text = transcription.content.replace("&", "&").replace("<", "<").replace(">", ">")
    story.append(Paragraph(transcript_text, normal_style))
    story.append(Spacer(1, 12))
    
    if insight:
        if insight.key_points:
            story.append(Paragraph("Key Points", heading_style))
            for point in insight.key_points:
                story.append(Paragraph(f"• {point}", normal_style))
            story.append(Spacer(1, 12))
        
        if insight.action_items:
            story.append(Paragraph("Action Items", heading_style))
            for item in insight.action_items:
                story.append(Paragraph(f"• {item}", normal_style))
            story.append(Spacer(1, 12))
        
        if insight.tags:
            story.append(Paragraph("Tags", heading_style))
            story.append(Paragraph(", ".join(insight.tags), normal_style))
            story.append(Spacer(1, 12))
    
    # Footer
    story.append(Spacer(1, 24))
    story.append(Paragraph(f"Exported: {format_timestamp(datetime.utcnow())}", normal_style))
    
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


# Endpoints


@router.post("/recordings/{recording_id}/export")
async def export_recording(
    recording_id: UUID,
    request: ExportRequest,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Export a recording in the specified format.

    Supported formats: txt, pdf, markdown, json
    """
    async with AsyncSessionLocal() as session:
        # Get recording and verify ownership
        recording = await ensure_user_ownership(Recording, recording_id, user_id, session)
        if not recording:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recording not found"
            )
        
        # Get transcription
        result = await session.execute(
            select(Transcription).where(Transcription.recording_id == recording_id)
        )
        transcription = result.scalar_one_or_none()
        
        if not transcription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transcription not found for this recording"
            )
        
        # Get insight if requested
        insight = None
        if request.include_insights:
            result = await session.execute(
                select(Insight).where(Insight.recording_id == recording_id)
            )
            insight = result.scalar_one_or_none()
        
        # Generate filename
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in recording.title)
        filename = f"{safe_title}_{timestamp}.{request.format}"
        
        # Export based on format
        if request.format == "txt":
            content = export_to_txt(recording, transcription, insight)
            return StreamingResponse(
                iter([content]),
                media_type="text/plain",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'}
            )
        
        elif request.format == "markdown":
            content = export_to_markdown(recording, transcription, insight)
            return StreamingResponse(
                iter([content]),
                media_type="text/markdown",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'}
            )
        
        elif request.format == "json":
            content = export_to_json(recording, transcription, insight)
            return StreamingResponse(
                iter([content]),
                media_type="application/json",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'}
            )
        
        elif request.format == "pdf":
            content = export_to_pdf(recording, transcription, insight)
            return StreamingResponse(
                iter([content]),
                media_type="application/pdf",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'}
            )
        
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported export format: {request.format}"
            )
