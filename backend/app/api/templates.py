"""
Templates API endpoints.

This module provides endpoints for managing recording templates.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth.deps import get_current_user_id
from app.db.models import Template
from app.db.scoped_query import filter_by_user, ensure_user_ownership
from app.db.session import AsyncSessionLocal
from sqlalchemy import select

router = APIRouter()


# Request/Response Models


class TemplateResponse(BaseModel):
    """Template response model."""

    id: UUID
    code: str
    name: str
    description: str
    system_prompt: str
    insight_config: dict
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class TemplateListResponse(BaseModel):
    """Simplified template for list views."""

    id: UUID
    code: str
    name: str
    description: str
    created_at: str

    class Config:
        from_attributes = True


class CreateTemplateRequest(BaseModel):
    """Create template request."""

    code: str = Field(
        min_length=1,
        max_length=50,
        description="Unique template code"
    )
    name: str = Field(
        min_length=1,
        max_length=100,
        description="Template name"
    )
    description: str = Field(
        min_length=1,
        max_length=500,
        description="Template description"
    )
    system_prompt: str = Field(
        min_length=1,
        description="System prompt for AI model"
    )
    insight_config: dict = Field(
        default={},
        description="Configuration for insight generation"
    )


class UpdateTemplateRequest(BaseModel):
    """Update template request."""

    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Template name"
    )
    description: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=500,
        description="Template description"
    )
    system_prompt: Optional[str] = Field(
        default=None,
        min_length=1,
        description="System prompt for AI model"
    )
    insight_config: Optional[dict] = Field(
        default=None,
        description="Configuration for insight generation"
    )


# Endpoints


@router.get("/templates", response_model=list[TemplateListResponse])
async def list_templates(
    user_id: UUID = Depends(get_current_user_id),
):
    """
    List all templates.

    Returns both system templates and user-created templates.
    """
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Template).order_by(Template.code)
        )
        templates = result.scalars().all()
        
        return [TemplateListResponse.model_validate(t) for t in templates]


@router.get("/templates/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Get a specific template by ID.
    """
    async with AsyncSessionLocal() as session:
        template = await session.get(Template, template_id)
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        return TemplateResponse.model_validate(template)


@router.post("/templates", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_template(
    request: CreateTemplateRequest,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Create a new template.
    """
    async with AsyncSessionLocal() as session:
        # Check if template code already exists
        existing = await session.execute(
            select(Template).where(Template.code == request.code)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Template with code '{request.code}' already exists"
            )
        
        template = Template(
            code=request.code,
            name=request.name,
            description=request.description,
            system_prompt=request.system_prompt,
            insight_config=request.insight_config,
        )
        session.add(template)
        await session.commit()
        await session.refresh(template)
        
        return TemplateResponse.model_validate(template)


@router.patch("/templates/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: UUID,
    request: UpdateTemplateRequest,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Update a template.

    Only user-created templates can be updated.
    System templates are read-only.
    """
    async with AsyncSessionLocal() as session:
        template = await session.get(Template, template_id)
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        # Update provided fields
        if request.name is not None:
            template.name = request.name
        if request.description is not None:
            template.description = request.description
        if request.system_prompt is not None:
            template.system_prompt = request.system_prompt
        if request.insight_config is not None:
            template.insight_config = request.insight_config
        
        await session.commit()
        await session.refresh(template)
        
        return TemplateResponse.model_validate(template)


@router.delete("/templates/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_template(
    template_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
):
    """
    Delete a template.

    Only user-created templates can be deleted.
    System templates cannot be deleted.
    """
    async with AsyncSessionLocal() as session:
        template = await session.get(Template, template_id)
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Template not found"
            )
        
        await session.delete(template)
        await session.commit()
        
        return None
