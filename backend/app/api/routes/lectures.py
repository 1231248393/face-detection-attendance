"""Kiosk lecture attendance — list today's sessions + face check-in/out."""

from __future__ import annotations

import logging
import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.admin import AdminErrorResponse
from app.schemas.auth import AuthErrorResponse
from app.schemas.lecture_attendance import (
    AttendanceEvent,
    LectureSessionListResponse,
    MarkAttendanceResponse,
)
from app.services.lecture_attendance import get_shared_lecture_attendance_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/lectures", tags=["lectures"])


@router.get(
    "/sessions",
    response_model=LectureSessionListResponse,
    summary="List lecture sessions for a class on a date (kiosk)",
    responses={404: {"model": AdminErrorResponse}},
)
def list_kiosk_sessions(
    db: Session = Depends(get_db),
    class_code: str = Query("D3ECB", alias="classCode"),
    session_date: date | None = Query(None, alias="date"),
) -> LectureSessionListResponse:
    return get_shared_lecture_attendance_service().list_sessions_for_kiosk(
        db, class_code=class_code, session_date=session_date
    )


@router.post(
    "/attendance",
    response_model=MarkAttendanceResponse,
    summary="Face check-in or check-out for a lecture",
    responses={
        400: {"model": AuthErrorResponse},
        403: {"model": AuthErrorResponse},
        404: {"model": AuthErrorResponse},
    },
)
async def mark_lecture_attendance(
    employee_id: Annotated[str, Form(alias="employee_id")],
    slot_id: Annotated[uuid.UUID, Form(alias="slot_id")],
    session_date: Annotated[date, Form(alias="date")],
    event: Annotated[AttendanceEvent, Form()],
    image: Annotated[UploadFile, File()],
    db: Session = Depends(get_db),
) -> MarkAttendanceResponse:
    image_bytes = await image.read()
    logger.info(
        "lecture_attendance | employee=%s | slot=%s | event=%s | date=%s",
        employee_id,
        slot_id,
        event,
        session_date,
    )
    return get_shared_lecture_attendance_service().mark_attendance(
        db,
        employee_id=employee_id,
        slot_id=slot_id,
        session_date=session_date,
        event=event,
        image_bytes=image_bytes,
        content_type=image.content_type,
    )
