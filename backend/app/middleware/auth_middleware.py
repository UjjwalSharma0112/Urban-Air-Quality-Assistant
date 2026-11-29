from typing import Optional

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User

PUBLIC_PATHS = {
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/api/health",
    "/api/auth/signup",
    "/api/auth/login",
    "/api/auth/demo-session",
    "/api/auth/google",
    "/api/auth/logout",
}


def extract_bearer_or_cookie_token(request: Request) -> Optional[str]:
    """Extract JWT from Authorization Bearer header or HttpOnly session cookie."""
    auth_header = request.headers.get("Authorization")
    if auth_header:
        scheme, _, token = auth_header.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()

    settings = get_settings()
    cookie_token = request.cookies.get(settings.COOKIE_NAME)
    if cookie_token:
        return cookie_token.strip()
    return None


class AuthMiddleware(BaseHTTPMiddleware):
    """HTTP middleware enforcing JWT authentication on protected API routes."""

    async def dispatch(self, request: Request, call_next):
        request.state.user_id = None
        request.state.token_payload = None

        if request.method == "OPTIONS":
            return await call_next(request)

        path = request.url.path.rstrip("/") or "/"
        is_public = path in PUBLIC_PATHS or not path.startswith("/api")

        token = extract_bearer_or_cookie_token(request)
        if token:
            try:
                payload = decode_access_token(token)
                request.state.user_id = payload.get("sub")
                request.state.token_payload = payload
            except jwt.PyJWTError:
                if not is_public:
                    return JSONResponse(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        content={"detail": "Invalid or expired authentication token."},
                        headers={"WWW-Authenticate": "Bearer"},
                    )

        if not is_public and not request.state.user_id:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Authentication required."},
                headers={"WWW-Authenticate": "Bearer"},
            )

        return await call_next(request)


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated User record from request state."""
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
