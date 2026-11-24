"""Lecture attendance API schemas (admin portal)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class LectureSessionType(StrEnum):
    L = "L"
    P = "P"
    T = "T"


class AttendanceStatus(StrEnum):
    PRESENT = "PRESENT"
    LATE = "LATE"
    INCOMPLETE = "INCOMPLETE"
    ABSENT = "ABSENT"


class AcademicClassItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    class_id: uuid.UUID = Field(alias="classId")
    class_code: str = Field(alias="classCode")
    class_name: str = Field(alias="className")
    plant_id: uuid.UUID = Field(alias="plantId")


class AcademicClassListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    classes: list[AcademicClassItem]


class TimetableSlotItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    slot_id: uuid.UUID = Field(alias="slotId")
    day_of_week: int = Field(alias="dayOfWeek")
    day_label: str = Field(alias="dayLabel")
    period_start: int = Field(alias="periodStart")
    period_end: int = Field(alias="periodEnd")
    duration_hours: int = Field(alias="durationHours")
    subject_code: str = Field(alias="subjectCode")
    subject_name: str = Field(alias="subjectName")
    session_type: LectureSessionType = Field(alias="sessionType")
    batch_code: str | None = Field(default=None, alias="batchCode")
    teacher_code: str = Field(alias="teacherCode")
    room_code: str = Field(alias="roomCode")
    starts_at_local: str = Field(alias="startsAtLocal")
    ends_at_local: str = Field(alias="endsAtLocal")


class WeeklyTimetableResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    class_id: uuid.UUID = Field(alias="classId")
    class_code: str = Field(alias="classCode")
    class_name: str = Field(alias="className")
    period_schedule: list[dict[str, str | int]] = Field(alias="periodSchedule")
    slots: list[TimetableSlotItem]


class LectureSessionItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    slot_id: uuid.UUID = Field(alias="slotId")
    session_date: date = Field(alias="sessionDate")
    day_label: str = Field(alias="dayLabel")
    period_start: int = Field(alias="periodStart")
    period_end: int = Field(alias="periodEnd")
    duration_hours: int = Field(alias="durationHours")
    subject_code: str = Field(alias="subjectCode")
    subject_name: str = Field(alias="subjectName")
    session_type: LectureSessionType = Field(alias="sessionType")
    batch_code: str | None = Field(default=None, alias="batchCode")
    teacher_code: str = Field(alias="teacherCode")
    room_code: str = Field(alias="roomCode")
    starts_at: datetime = Field(alias="startsAt")
    ends_at: datetime = Field(alias="endsAt")
    check_in_opens_at: datetime = Field(alias="checkInOpensAt")
    check_out_closes_at: datetime = Field(alias="checkOutClosesAt")
    present_count: int = Field(alias="presentCount")
    incomplete_count: int = Field(alias="incompleteCount")
    total_marked: int = Field(alias="totalMarked")


class LectureSessionListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    class_id: uuid.UUID = Field(alias="classId")
    class_code: str = Field(alias="classCode")
    session_date: date = Field(alias="sessionDate")
    sessions: list[LectureSessionItem]


class AttendanceRowItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    attendance_id: uuid.UUID = Field(alias="attendanceId")
    employee_id: str = Field(alias="employeeId")
    check_in_at: datetime | None = Field(default=None, alias="checkInAt")
    check_out_at: datetime | None = Field(default=None, alias="checkOutAt")
    duration_minutes: int | None = Field(default=None, alias="durationMinutes")
    status: AttendanceStatus


class LectureAttendanceListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    slot_id: uuid.UUID = Field(alias="slotId")
    session_date: date = Field(alias="sessionDate")
    subject_code: str = Field(alias="subjectCode")
    subject_name: str = Field(alias="subjectName")
    session_type: LectureSessionType = Field(alias="sessionType")
    batch_code: str | None = Field(default=None, alias="batchCode")
    teacher_code: str = Field(alias="teacherCode")
    room_code: str = Field(alias="roomCode")
    duration_hours: int = Field(alias="durationHours")
    starts_at: datetime = Field(alias="startsAt")
    ends_at: datetime = Field(alias="endsAt")
    summary: dict[str, int]
    rows: list[AttendanceRowItem]


class AttendanceEvent(StrEnum):
    CHECK_IN = "CHECK_IN"
    CHECK_OUT = "CHECK_OUT"


class MarkAttendanceResponse(BaseModel):
    """Kiosk face check-in / check-out result (HTTP 200 even when face mismatches)."""

    model_config = ConfigDict(populate_by_name=True, ser_json_by_alias=True)

    success: bool
    authenticated: bool
    event: AttendanceEvent
    employee_id: str = Field(alias="employeeId")
    slot_id: uuid.UUID = Field(alias="slotId")
    session_date: date = Field(alias="sessionDate")
    subject_code: str = Field(alias="subjectCode")
    subject_name: str = Field(alias="subjectName")
    status: AttendanceStatus | None = None
    check_in_at: datetime | None = Field(default=None, alias="checkInAt")
    check_out_at: datetime | None = Field(default=None, alias="checkOutAt")
    duration_minutes: int | None = Field(default=None, alias="durationMinutes")
    message: str
