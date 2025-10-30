from typing import Optional

import jwt
from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from src.config import settings

api_key_header = APIKeyHeader(name="x-api-key", auto_error=False)
http_bearer = HTTPBearer(auto_error=False)


def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> Optional[str]:
    if settings.API_KEY and api_key == settings.API_KEY:
        return api_key
    return None


def verify_jwt_token(credentials: Optional[HTTPAuthorizationCredentials] = Security(http_bearer)) -> Optional[dict]:
    if not credentials:
        return None
    try:
        payload = jwt.decode(credentials.credentials, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
        return payload
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


def auth_guard(api_key: Optional[str] = Depends(verify_api_key), jwt_payload: Optional[dict] = Depends(verify_jwt_token)) -> None:
    if settings.API_KEY is None and jwt_payload is None:
        # If no auth configured, allow in dev.
        if settings.ENV != "production":
            return
    if api_key is None and jwt_payload is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
