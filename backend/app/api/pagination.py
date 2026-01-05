"""
Pagination helpers for list endpoints

Implements cursor-based pagination as specified in spec.md.
"""
from typing import Generic, List, TypeVar, Optional
from pydantic import BaseModel

T = TypeVar('T', bound=BaseModel)


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard pagination response shape"""
    items: List[T]
    next_cursor: Optional[str] = None


def encode_cursor(value: int) -> str:
    """Encode a cursor value (typically a timestamp or ID) to a string"""
    return str(value)


def decode_cursor(cursor: str) -> int:
    """Decode a cursor string back to its value"""
    try:
        return int(cursor)
    except (ValueError, TypeError):
        raise ValueError("Invalid cursor format")
