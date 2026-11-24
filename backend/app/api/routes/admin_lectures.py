"""Admin lecture timetable + attendance routes."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.routes.admin import get_admin_session
from app.database.session import get_db
from app.schemas.admin import AdminErrorResponse
from app.schemas.lecture_attendance import (
    AcademicClassListResponse,
    LectureAttendanceListResponse,
    LectureSessionListResponse,
    WeeklyTimetableResponse,
)
from app.services.admin_auth import AdminSession
from app.services.lecture_attendance import get_shared_lecture_attendance_service

router = APIRouter(prefix="/admin", tags=["admin-lectures"])


@router.get(
    "/classes",
    response_model=AcademicClassListResponse,
    responses={401: {"model": AdminErrorResponse}, 403: {"model": AdminErrorResponse}},
)
def list_academic_classes(
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_admin_session),
    plant_id: uuid.UUID = Query(..., alias="plantId"),
) -> AcademicClassListResponse:
    return get_shared_lecture_attendance_service().list_classes(
        db, session, plant_id=plant_id
    )


@router.get(
    "/classes/{class_id}/timetable",
    response_model=WeeklyTimetableResponse,
    responses={
        401: {"model": AdminErrorResponse},
        403: {"model": AdminErrorResponse},
        404: {"model": AdminErrorResponse},
    },
)
def get_weekly_timetable(
    class_id: uuid.UUID,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_admin_session),
    plant_id: uuid.UUID = Query(..., alias="plantId"),
) -> WeeklyTimetableResponse:
    return get_shared_lecture_attendance_service().weekly_timetable(
        db, session, plant_id=plant_id, class_id=class_id
    )


@router.get(
    "/classes/{class_id}/sessions",
    response_model=LectureSessionListResponse,
    responses={
        401: {"model": AdminErrorResponse},
        403: {"model": AdminErrorResponse},
        404: {"model": AdminErrorResponse},
    },
)
def list_lecture_sessions(
    class_id: uuid.UUID,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_admin_session),
    plant_id: uuid.UUID = Query(..., alias="plantId"),
    session_date: date = Query(..., alias="date"),
) -> LectureSessionListResponse:
    return get_shared_lecture_attendance_service().list_sessions_for_date(
        db,
        session,
        plant_id=plant_id,
        class_id=class_id,
        session_date=session_date,
    )


@router.get(
    "/classes/{class_id}/sessions/{slot_id}/attendance",
    response_model=LectureAttendanceListResponse,
    responses={
        401: {"model": AdminErrorResponse},
        403: {"model": AdminErrorResponse},
        404: {"model": AdminErrorResponse},
    },
)
def list_lecture_attendance(
    class_id: uuid.UUID,
    slot_id: uuid.UUID,
    db: Session = Depends(get_db),
    session: AdminSession = Depends(get_admin_session),
    plant_id: uuid.UUID = Query(..., alias="plantId"),
    session_date: date = Query(..., alias="date"),
) -> LectureAttendanceListResponse:
    return get_shared_lecture_attendance_service().list_attendance(
        db,
        session,
        plant_id=plant_id,
        class_id=class_id,
        slot_id=slot_id,
        session_date=session_date,
    )
