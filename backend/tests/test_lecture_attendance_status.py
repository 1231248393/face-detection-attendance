"""Unit tests for lecture attendance status rules."""

from datetime import date, datetime, timezone

from app.schemas.lecture_attendance import AttendanceStatus
from app.services.lecture_attendance import (
    LOCAL_TZ,
    _derive_status,
    slot_window,
)


def _utc(local: datetime) -> datetime:
    return local.astimezone(timezone.utc)


def test_adcs_on_time_present():
    session_date = date(2026, 10, 30)
    starts, ends = slot_window(session_date, 1, 1, "L")
    check_in = _utc(datetime(2026, 10, 30, 8, 45, tzinfo=LOCAL_TZ))
    check_out = _utc(datetime(2026, 10, 30, 9, 25, tzinfo=LOCAL_TZ))
    assert (
        _derive_status(
            check_in,
            check_out,
            starts=starts,
            ends=ends,
            duration_hours=1,
        )
        == AttendanceStatus.PRESENT
    )


def test_adcs_late_check_in():
    session_date = date(2026, 10, 30)
    starts, ends = slot_window(session_date, 1, 1, "L")
    check_in = _utc(datetime(2026, 10, 30, 8, 50, tzinfo=LOCAL_TZ))
    check_out = _utc(datetime(2026, 10, 30, 9, 25, tzinfo=LOCAL_TZ))
    assert (
        _derive_status(
            check_in,
            check_out,
            starts=starts,
            ends=ends,
            duration_hours=1,
        )
        == AttendanceStatus.LATE
    )


def test_adcs_absent_after_nine():
    session_date = date(2026, 10, 30)
    starts, ends = slot_window(session_date, 1, 1, "L")
    check_in = _utc(datetime(2026, 10, 30, 9, 5, tzinfo=LOCAL_TZ))
    check_out = _utc(datetime(2026, 10, 30, 9, 25, tzinfo=LOCAL_TZ))
    assert (
        _derive_status(
            check_in,
            check_out,
            starts=starts,
            ends=ends,
            duration_hours=1,
        )
        == AttendanceStatus.ABSENT
    )


def test_mpmc_late_checkout_after_class():
    """P6 13:30 lecture: check-in 13:49, check-out 14:46 → LATE (not PARTIAL)."""
    session_date = date(2026, 10, 30)
    starts, ends = slot_window(session_date, 6, 6, "L")
    check_in = _utc(datetime(2026, 10, 30, 13, 49, tzinfo=LOCAL_TZ))
    check_out = _utc(datetime(2026, 10, 30, 14, 46, tzinfo=LOCAL_TZ))
    assert (
        _derive_status(
            check_in,
            check_out,
            starts=starts,
            ends=ends,
            duration_hours=1,
        )
        == AttendanceStatus.LATE
    )


def test_on_time_check_in_late_checkout_still_present():
    """08:40 in, 09:45 out — on-time check-in, forgot check-out until after grace."""
    session_date = date(2026, 10, 30)
    starts, ends = slot_window(session_date, 1, 1, "L")
    check_in = _utc(datetime(2026, 10, 30, 8, 40, tzinfo=LOCAL_TZ))
    check_out = _utc(datetime(2026, 10, 30, 9, 45, tzinfo=LOCAL_TZ))
    assert (
        _derive_status(
            check_in,
            check_out,
            starts=starts,
            ends=ends,
            duration_hours=1,
        )
        == AttendanceStatus.PRESENT
    )


def test_check_in_only_on_time_incomplete():
    session_date = date(2026, 10, 30)
    starts, ends = slot_window(session_date, 1, 1, "L")
    check_in = _utc(datetime(2026, 10, 30, 8, 40, tzinfo=LOCAL_TZ))
    assert (
        _derive_status(
            check_in,
            None,
            starts=starts,
            ends=ends,
            duration_hours=1,
        )
        == AttendanceStatus.INCOMPLETE
    )
