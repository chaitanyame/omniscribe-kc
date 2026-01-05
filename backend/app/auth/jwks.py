import httpx
import json
from typing import Dict, Optional
from jose import jwk, jwt
from jose.utils import base64url_decode
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class JWKSProvider:
    """Provider for fetching and caching JWKS from GoTrue"""
    
    def __init__(self):
        self.jwks_url = f"{settings.gotrue_url}/auth/v1/.well-known/jwks.json"
        self._jwks_cache: Optional[Dict] = None
        self._keys_by_kid: Dict[str, jwk.RSAKey] = {}
    
    async def get_jwks(self) -> Dict:
        """Fetch JWKS from GoTrue"""
        if self._jwks_cache is not None:
            return self._jwks_cache
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.jwks_url)
                response.raise_for_status()
                self._jwks_cache = response.json()
                
                # Build key lookup
                for key_data in self._jwks_cache.get("keys", []):
                    key = jwk.construct(key_data)
                    self._keys_by_kid[key.kid] = key
                
                logger.info(f"Loaded {len(self._keys_by_kid)} keys from JWKS")
                return self._jwks_cache
        except Exception as e:
            logger.error(f"Failed to fetch JWKS: {e}")
            raise
    
    async def get_key_by_kid(self, kid: str) -> Optional[jwk.RSAKey]:
        """Get a key by its key ID"""
        if not self._keys_by_kid:
            await self.get_jwks()
        return self._keys_by_kid.get(kid)


# Global JWKS provider
jwks_provider = JWKSProvider()


async def verify_jwt_locally(token: str) -> Dict:
    """
    Verify JWT locally using JWKS (fallback method)
    
    Returns the decoded token payload
    """
    try:
        # Decode JWT header to get kid
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        
        if not kid:
            raise ValueError("JWT missing 'kid' in header")
        
        # Get the key from JWKS
        key = await jwks_provider.get_key_by_kid(kid)
        if not key:
            raise ValueError(f"Key with kid={kid} not found in JWKS")
        
        # Verify and decode token
        payload = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience="authenticated",
            options={
                "verify_aud": False,  # GoTrue may not include audience
                "verify_exp": True,
            }
        )
        
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError("Token has expired")
    except jwt.JWTError as e:
        logger.error(f"JWT verification failed: {e}")
        raise ValueError(f"Invalid token: {str(e)}")
