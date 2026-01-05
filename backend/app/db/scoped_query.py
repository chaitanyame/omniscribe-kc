"""
Helper patterns for user-scoped queries (authorization guardrails)

All database queries must be scoped to the authenticated user_id.
This module provides helper functions to enforce user isolation.
"""
from sqlalchemy import select, update, delete
from sqlalchemy.sql import Select, Update, Delete
from typing import TypeVar, Generic, Type
from app.db.session import AsyncSession

T = TypeVar('T', bound=object)


async def ensure_user_ownership(
    session: AsyncSession,
    model_class: Type[T],
    resource_id: str,
    user_id: str,
    not_found_error: Exception
) -> None:
    """
    Ensure a resource belongs to the authenticated user.
    Raises not_found_error if resource doesn't exist or doesn't belong to user.
    
    This enforces user isolation by returning 404 for resources not owned by the user,
    preventing information leakage about other users' resources.
    """
    # Get the model's table
    table = model_class.__table__
    
    # Query for the resource with user_id check
    stmt = select(model_class).where(
        getattr(model_class, resource_id) == resource_id,
        getattr(model_class, 'user_id') == user_id
    )
    
    result = await session.execute(stmt)
    resource = result.scalar_one_or_none()
    
    if resource is None:
        # Resource doesn't exist or doesn't belong to user
        raise not_found_error
    
    return resource


async def filter_by_user(
    session: AsyncSession,
    model_class: Type[T],
    user_id: str,
    base_query: Select = None
) -> Select:
    """
    Add user_id filter to a base query.
    
    Ensures all queries are scoped to the authenticated user.
    """
    if base_query is None:
        query = select(model_class)
    else:
        query = base_query
    
    return query.where(getattr(model_class, 'user_id') == user_id)


async def update_by_user(
    session: AsyncSession,
    model_class: Type[T],
    resource_id: str,
    user_id: str,
    **kwargs
) -> None:
    """
    Update a resource, ensuring it belongs to the user.
    """
    # First verify ownership
    await ensure_user_ownership(session, model_class, resource_id, user_id, Exception("Not found"))
    
    # Build update statement
    stmt = (
        update(model_class)
        .where(getattr(model_class, resource_id) == resource_id)
        .where(getattr(model_class, 'user_id') == user_id)
        .values(**kwargs)
    )
    
    await session.execute(stmt)


async def delete_by_user(
    session: AsyncSession,
    model_class: Type[T],
    resource_id: str,
    user_id: str
) -> None:
    """
    Soft delete a resource, ensuring it belongs to the user.
    """
    # First verify ownership
    await ensure_user_ownership(session, model_class, resource_id, user_id, Exception("Not found"))
    
    # Build delete statement (soft delete for recordings)
    if hasattr(model_class, 'is_deleted'):
        stmt = (
            update(model_class)
            .where(getattr(model_class, resource_id) == resource_id)
            .where(getattr(model_class, 'user_id') == user_id)
            .values(is_deleted=True, deleted_at='NOW()')
        )
        await session.execute(stmt)
    else:
        # Hard delete for other resources
        stmt = (
            delete(model_class)
            .where(getattr(model_class, resource_id) == resource_id)
            .where(getattr(model_class, 'user_id') == user_id)
        )
        await session.execute(stmt)
