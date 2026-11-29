import secrets
from typing import Optional
from fastapi import Header, HTTPException, status
from app.config import settings


async def verify_internal_service_token(
    x_internal_service_key: Optional[str] = Header(None, alias="X-Internal-Service-Key"),
    authorization: Optional[str] = Header(None, alias="Authorization"),
) -> str:
    """
    Authenticate inter-service requests from Django/Celery to FastAPI.
    Accepts either 'X-Internal-Service-Key: <token>' or 'Authorization: Bearer <token>'.
    Uses constant-time comparison to prevent timing attacks.
    """
    token_to_verify: Optional[str] = None

    if x_internal_service_key:
        token_to_verify = x_internal_service_key.strip()
    elif authorization and authorization.startswith("Bearer "):
        token_to_verify = authorization.split(" ", 1)[1].strip()

    expected_key = settings.INTERNAL_SERVICE_KEY.strip()

    if not token_to_verify or not secrets.compare_digest(token_to_verify, expected_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "AUTHENTICATION_FAILED",
                "message": "Invalid or missing internal service token.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token_to_verify

