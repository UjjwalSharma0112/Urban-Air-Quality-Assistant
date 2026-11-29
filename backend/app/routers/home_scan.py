from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.database import get_db
from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.home_scan import HomeScanResponse
from app.services import household_service, home_scan_service

router = APIRouter(prefix="/api/home-scan", tags=["home-scan"])


@router.post(
    "/analyze",
    response_model=HomeScanResponse,
    status_code=status.HTTP_201_CREATED,
)
async def analyze_room_photo(
    file: UploadFile = File(...),
    room_hint: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.require_household(db, current_user)
    declared_size = getattr(file, "size", None)
    if isinstance(declared_size, int) and declared_size > 6 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Room photos must be smaller than 6 MB.",
        )
    image_bytes = await file.read()
    return await run_in_threadpool(
        home_scan_service.analyze_and_store,
        db,
        household,
        image_bytes,
        file.content_type or "application/octet-stream",
        file.filename,
        room_hint,
    )


@router.get("", response_model=List[HomeScanResponse])
def list_room_scans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    household = household_service.get_household_optional(db, current_user)
    if not household:
        return []
    return home_scan_service.list_scans(db, household.id)
