from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    hash_password,
    verify_google_id_token,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    GoogleAuthRequest,
    LoginRequest,
    SignupRequest,
    UserResponse,
)


class AuthService:
    """Business logic for local registration, login, and Google Sign-In."""

    @staticmethod
    def _build_auth_response(user: User) -> AuthResponse:
        token = create_access_token(
            subject=user.id,
            extra_claims={"email": user.email, "provider": user.auth_provider},
        )
        return AuthResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )

    @classmethod
    def signup(cls, db: Session, payload: SignupRequest) -> AuthResponse:
        normalized_email = payload.email.strip().lower()
        existing = db.query(User).filter(User.email == normalized_email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user = User(
            email=normalized_email,
            full_name=payload.full_name.strip() if payload.full_name else None,
            password_hash=hash_password(payload.password),
            auth_provider="local",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return cls._build_auth_response(user)

    @classmethod
    def login(cls, db: Session, payload: LoginRequest) -> AuthResponse:
        normalized_email = payload.email.strip().lower()
        user = db.query(User).filter(User.email == normalized_email).first()
        if not user or not user.password_hash:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is inactive.",
            )

        return cls._build_auth_response(user)

    @classmethod
    def demo_session(cls, db: Session) -> AuthResponse:
        user = (
            db.query(User)
            .filter(
                User.email == "demo@airvana.app",
                User.is_active.is_(True),
            )
            .first()
        )
        if not user:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The public demo is not available right now.",
            )
        return cls._build_auth_response(user)

    @classmethod
    def google_auth(cls, db: Session, payload: GoogleAuthRequest) -> AuthResponse:
        try:
            id_info = verify_google_id_token(payload.credential)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(exc),
            ) from exc

        google_sub = id_info["sub"]
        email = id_info["email"].strip().lower()
        full_name = id_info.get("name")
        avatar_url = id_info.get("picture")

        user = db.query(User).filter(User.google_sub == google_sub).first()
        if not user:
            user = db.query(User).filter(User.email == email).first()

        if user:
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This account is inactive.",
                )
            if not user.google_sub:
                user.google_sub = google_sub
            if user.auth_provider == "local":
                user.auth_provider = "local,google"
            if not user.full_name and full_name:
                user.full_name = full_name
            if avatar_url:
                user.avatar_url = avatar_url
            db.commit()
            db.refresh(user)
        else:
            user = User(
                email=email,
                full_name=full_name,
                google_sub=google_sub,
                avatar_url=avatar_url,
                auth_provider="google",
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        return cls._build_auth_response(user)
