from fastapi import Header, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import httpx
from app.auth.jwks import verify_jwt_locally
from app.errors import UnauthorizedError
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# Security scheme for Bearer tokens
security = HTTPBearer()


async def verify_token_remote(access_token: str) -> str:
    """
    Verify token by calling GoTrue /auth/v1/user endpoint (primary method)
    
    Returns: user_id (UUID string)
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"{settings.gotrue_url}/auth/v1/user",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            if response.status_code == 200:
                user_data = response.json()
                user_id = user_data.get("id")
                if user_id:
                    logger.info(f"Token verified remotely for user: {user_id}")
                    return user_id
                else:
                    logger.error("User data missing 'id' field")
                    raise UnauthorizedError("Invalid user data from auth service")
            elif response.status_code == 401:
                raise UnauthorizedError("Invalid or expired token")
            else:
                logger.error(f"Auth service returned {response.status_code}: {response.text}")
                raise UnauthorizedError("Authentication service unavailable")
    except httpx.TimeoutException:
        logger.warning("Auth service timeout, falling back to local JWT verification")
        # Fall back to local verification
        return await verify_token_local_fallback(access_token)
    except Exception as e:
        logger.error(f"Remote token verification failed: {e}")
        # Fall back to local verification
        return await verify_token_local_fallback(access_token)


async def verify_token_local_fallback(access_token: str) -> str:
    """
    Verify token locally using JWKS (fallback method)
    
    Returns: user_id (UUID string)
    """
    try:
        payload = await verify_jwt_locally(access_token)
        user_id = payload.get("sub")
        if user_id:
            logger.info(f"Token verified locally for user: {user_id}")
            return user_id
        else:
            raise UnauthorizedError("Token missing 'sub' claim")
    except ValueError as e:
        logger.error(f"Local JWT verification failed: {e}")
        raise UnauthorizedError(str(e))
    except Exception as e:
        logger.error(f"Unexpected error in JWT verification: {e}")
        raise UnauthorizedError("Token verification failed")


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """
    FastAPI dependency to extract and verify user_id from Bearer token
    
    This is the primary auth dependency for all protected endpoints.
    
    Returns: user_id (UUID string)
    """
    if not credentials or not credentials.credentials:
        raise UnauthorizedError("Missing authorization header")
    
    access_token = credentials.credentials
    
    try:
        user_id = await verify_token_remote(access_token)
        return user_id
    except UnauthorizedError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in auth dependency: {e}")
        raise UnauthorizedError("Authentication failed")


async def get_optional_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    )
) -> Optional[str]:
    """
    Optional auth dependency - returns None if no token provided
    
    Useful for endpoints that work for both authenticated and unauthenticated users.
    """
    if not credentials or not credentials.credentials:
        return None
    
    try:
        user_id = await verify_token_remote(credentials.credentials)
        return user_id
    except Exception:
        return None
