"""Lecture timetable + check-in/out attendance for admin portal.

Period clock (first lecture always 08:30; 1hr lectures; labs = 2hrs):
  1: 08:30–09:30  2: 09:30–10:30  3: 10:30–11:30
  4: break 11:30–12:30
  5: 12:30–13:30  6: 13:30–14:30  7: 14:30–15:30  8: 15:30–16:30

Attendance status (1hr example starting 08:30):
  PRESENT — on-time check-in (≤ start + 15 min) and check-out ≥ end − 10 min
            (late check-out after class end still PRESENT if check-in was on time)
  LATE    — check-in after on-time cutoff (through absent cutoff), any check-out after check-in
            (includes late check-out e.g. forgot until after class ends)
  ABSENT  — check-in after 09:00 (30 min after start; scales for 2hr labs)
  No PARTIAL status.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.enums import AdminPermissionCode
from app.common.exceptions import AdminError
from app.database.models.academic_class import AcademicClass
from app.database.models.lecture_attendance import LectureAttendance
from app.database.models.timetable_slot import TimetableSlot
from app.schemas.admin import AdminErrorCode
from app.schemas.lecture_attendance import (
    AcademicClassItem,
    AcademicClassListResponse,
    AttendanceEvent,
    AttendanceRowItem,
    AttendanceStatus,
    LectureAttendanceListResponse,
    LectureSessionItem,
    LectureSessionListResponse,
    LectureSessionType,
    MarkAttendanceResponse,
    TimetableSlotItem,
    WeeklyTimetableResponse,
)
from app.services.admin_auth import AdminSession
from app.services.admin_rbac import assert_permission, assert_can_manage_plant
from app.services.authentication import (
    AuthenticationService,
    get_shared_authentication_service,
)

DAY_LABELS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
LOCAL_TZ = ZoneInfo("Asia/Kolkata")

# period -> (start_hour, start_minute) — Period 1 always 08:30
PERIOD_START: dict[int, tuple[int, int]] = {
    1: (8, 30),
    2: (9, 30),
    3: (10, 30),
    5: (12, 30),
    6: (13, 30),
    7: (14, 30),
    8: (15, 30),
}

CHECK_IN_GRACE_MINUTES = 10
CHECK_OUT_GRACE_MINUTES = 10
# On-time check-in through start + 15 min (e.g. 08:30–08:45 for P1).
ON_TIME_CHECK_IN_MINUTES = 15
# Absent if check-in after start + 30 min for 1hr; scales with session length.
ABSENT_AFTER_MINUTES_PER_HOUR = 30
# On-time present: check-out at or after this (10 min before scheduled end).
PRESENT_CHECKOUT_BEFORE_END_MINUTES = 10


def period_schedule_public() -> list[dict[str, str | int]]:
    rows: list[dict[str, str | int]] = []
    for period in range(1, 9):
        if period == 4:
            rows.append(
                {
                    "period": 4,
                    "label": "Break",
                    "startsAtLocal": "11:30",
                    "endsAtLocal": "12:30",
                    "durationHours": 1,
                }
            )
            continue
        start_h, start_m = PERIOD_START[period]
        end_dt = datetime(2000, 1, 1, start_h, start_m) + timedelta(hours=1)
        rows.append(
            {
                "period": period,
                "label": f"Period {period}",
                "startsAtLocal": f"{start_h:02d}:{start_m:02d}",
                "endsAtLocal": f"{end_dt.hour:02d}:{end_dt.minute:02d}",
                "durationHours": 1,
            }
        )
    return rows


def _local_dt(session_date: date, hour: int, minute: int) -> datetime:
    return datetime(
        session_date.year,
        session_date.month,
        session_date.day,
        hour,
        minute,
        tzinfo=LOCAL_TZ,
    )


def _duration_hours(session_type: str, period_start: int = 1, period_end: int = 1) -> int:
    """Fixed lengths: Lecture/Tutorial = 1hr, Lab/Practical = 2hr."""
    _ = (period_start, period_end)  # periods only anchor start time
    if session_type == "P":
        return 2
    return 1


def _display_period_end(session_type: str, period_start: int, period_end: int) -> int:
    """Labs always cover two period numbers for display; L/T stay one period."""
    if session_type == "P":
        # Skip break (period 4): 3→5, otherwise start+1
        if period_end > period_start:
            return period_end
        nxt = period_start + 1
        if nxt == 4:
            nxt = 5
        return nxt
    return period_start


def slot_window(
    session_date: date,
    period_start: int,
    period_end: int,
    session_type: str = "L",
) -> tuple[datetime, datetime]:
    if period_start not in PERIOD_START:
        raise AdminError(
            f"Invalid period_start {period_start}",
            code=AdminErrorCode.INVALID_REQUEST,
            http_status=400,
        )
    start_h, start_m = PERIOD_START[period_start]
    starts = _local_dt(session_date, start_h, start_m)
    hours = _duration_hours(session_type, period_start, period_end)
    ends = starts + timedelta(hours=hours)
    return starts, ends


def _absent_after(starts: datetime, duration_hours: int) -> datetime:
    return starts + timedelta(minutes=ABSENT_AFTER_MINUTES_PER_HOUR * duration_hours)


def _on_time_check_in_deadline(starts: datetime) -> datetime:
    return starts + timedelta(minutes=ON_TIME_CHECK_IN_MINUTES)


def _derive_status(
    check_in_at: datetime | None,
    check_out_at: datetime | None,
    *,
    starts: datetime,
    ends: datetime,
    duration_hours: int,
) -> AttendanceStatus:
    """Classify attendance from check-in/out vs lecture window (Asia/Kolkata).

    Example 1hr lecture 08:30–09:30:
      check-in ≤ 08:45 + check-out ≥ 09:20 → PRESENT
      check-in 08:46–09:00 + valid check-out → LATE
      check-in after 09:00 → ABSENT
    """
    if not check_in_at and not check_out_at:
        return AttendanceStatus.ABSENT

    on_time_end = _on_time_check_in_deadline(starts)
    absent_after = _absent_after(starts, duration_hours)
    present_min_checkout = ends - timedelta(minutes=PRESENT_CHECKOUT_BEFORE_END_MINUTES)

    if check_in_at is not None:
        local_in = check_in_at.astimezone(LOCAL_TZ)
        if local_in > absent_after:
            return AttendanceStatus.ABSENT

    if check_out_at is None:
        if check_in_at is None:
            return AttendanceStatus.INCOMPLETE
        local_in = check_in_at.astimezone(LOCAL_TZ)
        if local_in > absent_after:
            return AttendanceStatus.ABSENT
        return AttendanceStatus.INCOMPLETE

    if check_in_at is None:
        return AttendanceStatus.INCOMPLETE

    local_in = check_in_at.astimezone(LOCAL_TZ)
    local_out = check_out_at.astimezone(LOCAL_TZ)

    if local_in > absent_after:
        return AttendanceStatus.ABSENT

    if local_out <= local_in:
        return AttendanceStatus.INCOMPLETE

    # Late check-in (e.g. 13:49 for 13:30 class) — always LATE once checked out.
    if local_in > on_time_end:
        return AttendanceStatus.LATE

    # On-time check-in: present if stayed until near end; late check-out still PRESENT
    # (forgot to scan at 09:30 but checked in on time).
    if local_out >= present_min_checkout:
        return AttendanceStatus.PRESENT

    return AttendanceStatus.LATE


def _check_in_timing_message(
    check_in_at: datetime,
    *,
    starts: datetime,
    duration_hours: int,
) -> str:
    local_in = check_in_at.astimezone(LOCAL_TZ)
    on_time_end = _on_time_check_in_deadline(starts)
    absent_after = _absent_after(starts, duration_hours)
    if local_in > absent_after:
        return " Check-in after cutoff — recorded as absent."
    if local_in > on_time_end:
        return " Late check-in — complete check-out to record as late."
    return " On-time check-in — check out by lecture end."


def _slot_item(slot: TimetableSlot) -> TimetableSlotItem:
    start_h, start_m = PERIOD_START.get(slot.period_start, (0, 0))
    hours = _duration_hours(slot.session_type, slot.period_start, slot.period_end)
    display_end = _display_period_end(
        slot.session_type, slot.period_start, slot.period_end
    )
    end_base = datetime(2000, 1, 1, start_h, start_m) + timedelta(hours=hours)
    return TimetableSlotItem(
        slotId=slot.slot_id,
        dayOfWeek=slot.day_of_week,
        dayLabel=DAY_LABELS[slot.day_of_week],
        periodStart=slot.period_start,
        periodEnd=display_end,
        durationHours=hours,
        subjectCode=slot.subject_code,
        subjectName=slot.subject_name,
        sessionType=LectureSessionType(slot.session_type),
        batchCode=slot.batch_code,
        teacherCode=slot.teacher_code,
        roomCode=slot.room_code,
        startsAtLocal=f"{start_h:02d}:{start_m:02d}",
        endsAtLocal=f"{end_base.hour:02d}:{end_base.minute:02d}",
    )


class LectureAttendanceService:
    def list_classes(
        self,
        db: Session,
        session: AdminSession,
        *,
        plant_id: uuid.UUID,
    ) -> AcademicClassListResponse:
        assert_permission(session, AdminPermissionCode.LECTURE_ATTENDANCE_VIEW)
        assert_can_manage_plant(session, plant_id)

        rows = db.scalars(
            select(AcademicClass)
            .where(
                AcademicClass.plant_id == plant_id,
                AcademicClass.is_active.is_(True),
            )
            .order_by(AcademicClass.class_code)
        ).all()
        return AcademicClassListResponse(
            classes=[
                AcademicClassItem(
                    classId=row.class_id,
                    classCode=row.class_code,
                    className=row.class_name,
                    plantId=row.plant_id,
                )
                for row in rows
            ]
        )

    def weekly_timetable(
        self,
        db: Session,
        session: AdminSession,
        *,
        plant_id: uuid.UUID,
        class_id: uuid.UUID,
    ) -> WeeklyTimetableResponse:
        assert_permission(session, AdminPermissionCode.LECTURE_ATTENDANCE_VIEW)
        assert_can_manage_plant(session, plant_id)
        academic = self._get_class(db, plant_id=plant_id, class_id=class_id)
        slots = db.scalars(
            select(TimetableSlot)
            .where(
                TimetableSlot.class_id == class_id,
                TimetableSlot.is_active.is_(True),
            )
            .order_by(
                TimetableSlot.day_of_week,
                TimetableSlot.period_start,
                TimetableSlot.batch_code,
            )
        ).all()
        return WeeklyTimetableResponse(
            classId=academic.class_id,
            classCode=academic.class_code,
            className=academic.class_name,
            periodSchedule=period_schedule_public(),
            slots=[_slot_item(slot) for slot in slots],
        )

    def list_sessions_for_date(
        self,
        db: Session,
        session: AdminSession,
        *,
        plant_id: uuid.UUID,
        class_id: uuid.UUID,
        session_date: date,
    ) -> LectureSessionListResponse:
        assert_permission(session, AdminPermissionCode.LECTURE_ATTENDANCE_VIEW)
        assert_can_manage_plant(session, plant_id)
        academic = self._get_class(db, plant_id=plant_id, class_id=class_id)
        return self._build_sessions_response(
            db, academic=academic, session_date=session_date
        )

    def _build_sessions_response(
        self,
        db: Session,
        *,
        academic: AcademicClass,
        session_date: date,
    ) -> LectureSessionListResponse:
        dow = session_date.weekday()  # Mon=0
        slots = db.scalars(
            select(TimetableSlot)
            .where(
                TimetableSlot.class_id == academic.class_id,
                TimetableSlot.day_of_week == dow,
                TimetableSlot.is_active.is_(True),
            )
            .order_by(TimetableSlot.period_start, TimetableSlot.batch_code)
        ).all()

        sessions: list[LectureSessionItem] = []
        for slot in slots:
            starts, ends = slot_window(
                session_date,
                slot.period_start,
                slot.period_end,
                slot.session_type,
            )
            counts = self._attendance_counts(
                db, slot_id=slot.slot_id, session_date=session_date
            )
            display_end = _display_period_end(
                slot.session_type, slot.period_start, slot.period_end
            )
            sessions.append(
                LectureSessionItem(
                    slotId=slot.slot_id,
                    sessionDate=session_date,
                    dayLabel=DAY_LABELS[dow],
                    periodStart=slot.period_start,
                    periodEnd=display_end,
                    durationHours=_duration_hours(
                        slot.session_type, slot.period_start, slot.period_end
                    ),
                    subjectCode=slot.subject_code,
                    subjectName=slot.subject_name,
                    sessionType=LectureSessionType(slot.session_type),
                    batchCode=slot.batch_code,
                    teacherCode=slot.teacher_code,
                    roomCode=slot.room_code,
                    startsAt=starts.astimezone(timezone.utc),
                    endsAt=ends.astimezone(timezone.utc),
                    checkInOpensAt=starts.astimezone(timezone.utc),
                    checkOutClosesAt=(
                        ends + timedelta(minutes=CHECK_OUT_GRACE_MINUTES)
                    ).astimezone(timezone.utc),
                    presentCount=counts["PRESENT"],
                    incompleteCount=counts["INCOMPLETE"],
                    totalMarked=sum(counts.values()),
                )
            )

        return LectureSessionListResponse(
            classId=academic.class_id,
            classCode=academic.class_code,
            sessionDate=session_date,
            sessions=sessions,
        )

    def list_attendance(
        self,
        db: Session,
        session: AdminSession,
        *,
        plant_id: uuid.UUID,
        class_id: uuid.UUID,
        slot_id: uuid.UUID,
        session_date: date,
    ) -> LectureAttendanceListResponse:
        assert_permission(session, AdminPermissionCode.LECTURE_ATTENDANCE_VIEW)
        assert_can_manage_plant(session, plant_id)
        self._get_class(db, plant_id=plant_id, class_id=class_id)
        slot = db.get(TimetableSlot, slot_id)
        if slot is None or slot.class_id != class_id:
            raise AdminError(
                "Timetable slot not found.",
                code=AdminErrorCode.SLOT_NOT_FOUND,
                http_status=404,
            )

        starts, ends = slot_window(
            session_date,
            slot.period_start,
            slot.period_end,
            slot.session_type,
        )
        duration_hours = _duration_hours(
            slot.session_type, slot.period_start, slot.period_end
        )

        rows = db.scalars(
            select(LectureAttendance)
            .where(
                LectureAttendance.slot_id == slot_id,
                LectureAttendance.session_date == session_date,
            )
            .order_by(LectureAttendance.employee_id)
        ).all()

        items: list[AttendanceRowItem] = []
        summary = {
            "PRESENT": 0,
            "LATE": 0,
            "INCOMPLETE": 0,
            "ABSENT": 0,
        }
        for row in rows:
            status = _derive_status(
                row.check_in_at,
                row.check_out_at,
                starts=starts,
                ends=ends,
                duration_hours=duration_hours,
            )
            duration = None
            if row.check_in_at and row.check_out_at:
                duration = int(
                    (row.check_out_at - row.check_in_at).total_seconds() // 60
                )
            summary[status.value] = summary.get(status.value, 0) + 1
            items.append(
                AttendanceRowItem(
                    attendanceId=row.attendance_id,
                    employeeId=row.employee_id,
                    checkInAt=row.check_in_at,
                    checkOutAt=row.check_out_at,
                    durationMinutes=duration,
                    status=status,
                )
            )

        return LectureAttendanceListResponse(
            slotId=slot.slot_id,
            sessionDate=session_date,
            subjectCode=slot.subject_code,
            subjectName=slot.subject_name,
            sessionType=LectureSessionType(slot.session_type),
            batchCode=slot.batch_code,
            teacherCode=slot.teacher_code,
            roomCode=slot.room_code,
            durationHours=duration_hours,
            startsAt=starts.astimezone(timezone.utc),
            endsAt=ends.astimezone(timezone.utc),
            summary=summary,
            rows=items,
        )

    def _get_class(
        self,
        db: Session,
        *,
        plant_id: uuid.UUID,
        class_id: uuid.UUID,
    ) -> AcademicClass:
        academic = db.get(AcademicClass, class_id)
        if academic is None or academic.plant_id != plant_id or not academic.is_active:
            raise AdminError(
                "Academic class not found for this plant.",
                code=AdminErrorCode.CLASS_NOT_FOUND,
                http_status=404,
            )
        return academic

    def list_sessions_for_kiosk(
        self,
        db: Session,
        *,
        class_code: str = "D3ECB",
        session_date: date | None = None,
    ) -> LectureSessionListResponse:
        """Public kiosk listing — today's (or given) lectures for a class code."""
        day = session_date or datetime.now(LOCAL_TZ).date()
        academic = db.scalar(
            select(AcademicClass).where(
                AcademicClass.class_code == class_code.strip().upper(),
                AcademicClass.is_active.is_(True),
            )
        )
        if academic is None:
            raise AdminError(
                f"Class '{class_code}' not found.",
                code=AdminErrorCode.CLASS_NOT_FOUND,
                http_status=404,
            )
        return self._build_sessions_response(
            db, academic=academic, session_date=day
        )

    def mark_attendance(
        self,
        db: Session,
        *,
        employee_id: str,
        slot_id: uuid.UUID,
        session_date: date,
        event: AttendanceEvent,
        image_bytes: bytes,
        content_type: str | None,
        auth_service: AuthenticationService | None = None,
    ) -> MarkAttendanceResponse:
        """Face-verify then record CHECK_IN or CHECK_OUT for a lecture slot."""
        auth = auth_service or get_shared_authentication_service()
        slot = db.get(TimetableSlot, slot_id)
        if slot is None or not slot.is_active:
            raise AdminError(
                "Lecture slot not found.",
                code=AdminErrorCode.SLOT_NOT_FOUND,
                http_status=404,
            )
        academic = db.get(AcademicClass, slot.class_id)
        if academic is None or not academic.is_active:
            raise AdminError(
                "Academic class not found.",
                code=AdminErrorCode.CLASS_NOT_FOUND,
                http_status=404,
            )

        auth_result = auth.authenticate(
            db,
            employee_id=employee_id,
            image_bytes=image_bytes,
            content_type=content_type,
        )
        if not auth_result.authenticated:
            return MarkAttendanceResponse(
                success=False,
                authenticated=False,
                event=event,
                employeeId=auth_result.employee_id,
                slotId=slot.slot_id,
                sessionDate=session_date,
                subjectCode=slot.subject_code,
                subjectName=slot.subject_name,
                status=None,
                message="Face did not match. Attendance not recorded.",
            )

        now = datetime.now(timezone.utc)
        starts, ends = slot_window(
            session_date,
            slot.period_start,
            slot.period_end,
            slot.session_type,
        )
        duration_hours = _duration_hours(
            slot.session_type, slot.period_start, slot.period_end
        )

        row = db.scalar(
            select(LectureAttendance).where(
                LectureAttendance.slot_id == slot_id,
                LectureAttendance.session_date == session_date,
                LectureAttendance.employee_id == auth_result.employee_id,
            )
        )
        if row is None:
            row = LectureAttendance(
                plant_id=academic.plant_id,
                class_id=academic.class_id,
                slot_id=slot.slot_id,
                session_date=session_date,
                employee_id=auth_result.employee_id,
                status=AttendanceStatus.INCOMPLETE.value,
            )
            db.add(row)

        if event == AttendanceEvent.CHECK_IN:
            if row.check_in_at is not None:
                db.commit()
                return MarkAttendanceResponse(
                    success=False,
                    authenticated=True,
                    event=event,
                    employeeId=auth_result.employee_id,
                    slotId=slot.slot_id,
                    sessionDate=session_date,
                    subjectCode=slot.subject_code,
                    subjectName=slot.subject_name,
                    status=AttendanceStatus(row.status),
                    checkInAt=row.check_in_at,
                    checkOutAt=row.check_out_at,
                    durationMinutes=_duration_minutes(row),
                    message="Already checked in for this lecture.",
                )
            row.check_in_at = now
            message = (
                f"Check-in recorded for {slot.subject_code} "
                f"({slot.session_type}). Scan again at lecture end."
            ) + _check_in_timing_message(
                now, starts=starts, duration_hours=duration_hours
            )
        else:
            if row.check_in_at is None:
                # Allow check-out-only as incomplete/partial trail
                row.check_in_at = None
            if row.check_out_at is not None:
                db.commit()
                return MarkAttendanceResponse(
                    success=False,
                    authenticated=True,
                    event=event,
                    employeeId=auth_result.employee_id,
                    slotId=slot.slot_id,
                    sessionDate=session_date,
                    subjectCode=slot.subject_code,
                    subjectName=slot.subject_name,
                    status=AttendanceStatus(row.status),
                    checkInAt=row.check_in_at,
                    checkOutAt=row.check_out_at,
                    durationMinutes=_duration_minutes(row),
                    message="Already checked out for this lecture.",
                )
            row.check_out_at = now
            message = f"Check-out recorded for {slot.subject_code} ({slot.session_type})."

        row.status = _derive_status(
            row.check_in_at,
            row.check_out_at,
            starts=starts,
            ends=ends,
            duration_hours=duration_hours,
        ).value
        row.updated_at = now
        db.commit()
        db.refresh(row)

        window_note = ""
        local_now = datetime.now(LOCAL_TZ)
        if event == AttendanceEvent.CHECK_IN and not (
            starts - timedelta(minutes=CHECK_IN_GRACE_MINUTES)
            <= local_now
            <= starts + timedelta(minutes=30)
        ):
            window_note = " (outside usual start window)"
        if event == AttendanceEvent.CHECK_OUT and not (
            ends - timedelta(minutes=30)
            <= local_now
            <= ends + timedelta(minutes=CHECK_OUT_GRACE_MINUTES)
        ):
            window_note = " (outside usual end window)"

        return MarkAttendanceResponse(
            success=True,
            authenticated=True,
            event=event,
            employeeId=auth_result.employee_id,
            slotId=slot.slot_id,
            sessionDate=session_date,
            subjectCode=slot.subject_code,
            subjectName=slot.subject_name,
            status=AttendanceStatus(row.status),
            checkInAt=row.check_in_at,
            checkOutAt=row.check_out_at,
            durationMinutes=_duration_minutes(row),
            message=message + window_note,
        )

    def _attendance_counts(
        self,
        db: Session,
        *,
        slot_id: uuid.UUID,
        session_date: date,
    ) -> dict[str, int]:
        rows = db.execute(
            select(LectureAttendance.status, func.count())
            .where(
                LectureAttendance.slot_id == slot_id,
                LectureAttendance.session_date == session_date,
            )
            .group_by(LectureAttendance.status)
        ).all()
        counts = {"PRESENT": 0, "LATE": 0, "INCOMPLETE": 0, "ABSENT": 0}
        for status, count in rows:
            counts[str(status)] = int(count)
        return counts


def _duration_minutes(row: LectureAttendance) -> int | None:
    if row.check_in_at and row.check_out_at:
        return int((row.check_out_at - row.check_in_at).total_seconds() // 60)
    return None


_shared: LectureAttendanceService | None = None


def get_shared_lecture_attendance_service() -> LectureAttendanceService:
    global _shared
    if _shared is None:
        _shared = LectureAttendanceService()
    return _shared
