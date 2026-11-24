"""ORM models package — import all models so Alembic metadata is complete."""

from app.database.models.academic_class import AcademicClass
from app.database.models.admin_permission import AdminPermission
from app.database.models.admin_role import AdminRole
from app.database.models.admin_role_permission import AdminRolePermission
from app.database.models.audit_log import AuditLog
from app.database.models.employee import Employee
from app.database.models.enrollment import Enrollment
from app.database.models.lecture_attendance import LectureAttendance
from app.database.models.plant import Plant
from app.database.models.raw_image import RawImage
from app.database.models.registration_request import RegistrationRequest
from app.database.models.timetable_slot import TimetableSlot

__all__ = [
    "Plant",
    "Employee",
    "Enrollment",
    "RegistrationRequest",
    "RawImage",
    "AdminRole",
    "AdminPermission",
    "AdminRolePermission",
    "AuditLog",
    "AcademicClass",
    "TimetableSlot",
    "LectureAttendance",
]
