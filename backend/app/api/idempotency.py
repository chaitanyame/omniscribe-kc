"""
Idempotency middleware and utilities

Implements idempotency for retry-safe write endpoints as specified in spec.md.
"""
import hashlib
import json
from typing import Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.sql import Select
from app.db.session import AsyncSession
from app.errors import ConflictError


async def check_idempotency(
    session: AsyncSession,
    user_id: str,
    idempotency_key: str,
    request_method: str,
    request_path: str,
    request_body: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """
    Check if an idempotency key has been used before.
    
    Returns the cached response if key exists and matches the request hash.
    Returns None if key doesn't exist (safe to proceed).
    Raises ConflictError if key exists with different hash.
    """
    from app.db import idempotency_keys
    
    # Calculate request hash
    request_hash = hashlib.sha256(
        json.dumps(request_body, sort_keys=True).encode()
    ).hexdigest()
    
    # Query for existing idempotency record
    stmt = select(idempotency_keys).where(
        idempotency_keys.user_id == user_id,
        idempotency_keys.idempotency_key == idempotency_key
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    
    if existing:
        # Check if request hash matches
        if existing.request_hash != request_hash:
            # Different request with same key - conflict
            raise ConflictError(
                "Idempotency key was already used with a different request",
                details={"idempotency_key": idempotency_key}
            )
        
        # Same request - return cached response
        return {
            "status": existing.response_status,
            "body": existing.response_body
        }
    
    return None


async def store_idempotency(
    session: AsyncSession,
    user_id: str,
    idempotency_key: str,
    request_method: str,
    request_path: str,
    request_body: Dict[str, Any],
    response_status: int,
    response_body: Dict[str, Any]
) -> None:
    """
    Store an idempotency record for future requests.
    """
    from app.db import idempotency_keys
    
    # Calculate request hash
    request_hash = hashlib.sha256(
        json.dumps(request_body, sort_keys=True).encode()
    ).hexdigest()
    
    # Create idempotency record
    from sqlalchemy import insert
    stmt = insert(idempotency_keys).values(
        user_id=user_id,
        idempotency_key=idempotency_key,
        request_method=request_method,
        request_path=request_path,
        request_hash=request_hash,
        response_status=response_status,
        response_body=response_body
    )
    
    await session.execute(stmt)
