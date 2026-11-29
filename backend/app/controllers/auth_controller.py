from fastapi import Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    GoogleAuthRequest,
    LoginRequest,
    MessageResponse,
    SignupRequest,
    UserResponse,
)
from app.services.auth_service import AuthService


class AuthController:
    """Controller mediating HTTP auth requests/cookies and AuthService."""

    @staticmethod
    def _set_auth_cookie(response: Response, token: str) -> None:
        settings = get_settings()
        response.set_cookie(
            key=settings.COOKIE_NAME,
            value=token,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
            max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            path="/",
        )

    @classmethod
    def signup(
        cls,
        payload: SignupRequest,
        response: Response,
        db: Session,
    ) -> AuthResponse:
        result = AuthService.signup(db, payload)
        cls._set_auth_cookie(response, result.access_token)
        return result

    @classmethod
    def login(
        cls,
        payload: LoginRequest,
        response: Response,
        db: Session,
    ) -> AuthResponse:
        result = AuthService.login(db, payload)
        cls._set_auth_cookie(response, result.access_token)
        return result

    @classmethod
    def demo_session(
        cls,
        response: Response,
        db: Session,
    ) -> AuthResponse:
        result = AuthService.demo_session(db)
        cls._set_auth_cookie(response, result.access_token)
        return result

    @classmethod
    def google_auth(
        cls,
        payload: GoogleAuthRequest,
        response: Response,
        db: Session,
    ) -> AuthResponse:
        result = AuthService.google_auth(db, payload)
        cls._set_auth_cookie(response, result.access_token)
        return result

    @staticmethod
    def logout(response: Response) -> MessageResponse:
        settings = get_settings()
        response.delete_cookie(
            key=settings.COOKIE_NAME,
            path="/",
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
        )
        return MessageResponse(message="Logged out successfully.")

    @staticmethod
    def me(current_user: User) -> UserResponse:
        return UserResponse.model_validate(current_user)
