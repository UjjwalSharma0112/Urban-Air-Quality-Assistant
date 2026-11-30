from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.controllers.auth_controller import AuthController
from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    GoogleAuthRequest,
    LoginRequest,
    MessageResponse,
    SignupRequest,
    UserResponse,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    payload: SignupRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Register a new email/password account."""
    return AuthController.signup(payload, response, db)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Authenticate an existing email/password account."""
    return AuthController.login(payload, response, db)


@router.post("/google", response_model=AuthResponse)
def google_auth(
    payload: GoogleAuthRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """Authenticate or register via a verified Google ID token."""
    return AuthController.google_auth(payload, response, db)


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response):
    """Clear the backend auth session cookie."""
    return AuthController.logout(response)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user (protected by AuthMiddleware)."""
    return AuthController.me(current_user)
