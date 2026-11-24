"""Lecture attendance tables + LECTURE_ATTENDANCE_VIEW permission.

Supports D3ECB-style weekly timetable, 1hr lectures / 2hr labs,
and check-in / check-out face attendance rows for admin portal.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261029_0015"
down_revision: Union[str, Sequence[str], None] = "20260909_0014"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PERMISSION = "LECTURE_ATTENDANCE_VIEW"
_CATALOG_DESCRIPTION = (
    "View class timetable and lecture check-in/check-out attendance "
    "(Electronics D3ECB and similar)."
)


def upgrade() -> None:
    op.create_table(
        "academic_classes",
        sa.Column(
            "class_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "plant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("plants.plant_id"),
            nullable=False,
        ),
        sa.Column("class_code", sa.Text(), nullable=False),
        sa.Column("class_name", sa.Text(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("plant_id", "class_code", name="uq_academic_classes_plant_code"),
    )

    op.create_table(
        "timetable_slots",
        sa.Column(
            "slot_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "class_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("academic_classes.class_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("day_of_week", sa.Integer(), nullable=False),  # 0=Mon .. 4=Fri
        sa.Column("period_start", sa.Integer(), nullable=False),
        sa.Column("period_end", sa.Integer(), nullable=False),
        sa.Column("subject_code", sa.Text(), nullable=False),
        sa.Column("subject_name", sa.Text(), nullable=False),
        sa.Column("session_type", sa.Text(), nullable=False),  # L | P | T
        sa.Column("batch_code", sa.Text(), nullable=True),
        sa.Column("teacher_code", sa.Text(), nullable=False),
        sa.Column("room_code", sa.Text(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.CheckConstraint(
            "day_of_week >= 0 AND day_of_week <= 6",
            name="ck_timetable_slots_dow",
        ),
        sa.CheckConstraint(
            "period_start >= 1 AND period_end >= period_start",
            name="ck_timetable_slots_periods",
        ),
        sa.CheckConstraint(
            "session_type IN ('L', 'P', 'T')",
            name="ck_timetable_slots_type",
        ),
    )
    op.create_index(
        "ix_timetable_slots_class_day",
        "timetable_slots",
        ["class_id", "day_of_week"],
    )

    op.create_table(
        "lecture_attendance",
        sa.Column(
            "attendance_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "plant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("plants.plant_id"),
            nullable=False,
        ),
        sa.Column(
            "class_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("academic_classes.class_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "slot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("timetable_slots.slot_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("employee_id", sa.Text(), nullable=False),
        sa.Column("check_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("check_out_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.Text(),
            nullable=False,
            server_default="INCOMPLETE",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint(
            "slot_id",
            "session_date",
            "employee_id",
            name="uq_lecture_attendance_slot_date_employee",
        ),
        sa.CheckConstraint(
            "status IN ('PRESENT', 'INCOMPLETE', 'ABSENT', 'PARTIAL')",
            name="ck_lecture_attendance_status",
        ),
    )
    op.create_index(
        "ix_lecture_attendance_session",
        "lecture_attendance",
        ["slot_id", "session_date"],
    )

    conn = op.get_bind()
    conn.execute(
        sa.text(
            """
            INSERT INTO admin_permissions (permission_code, description)
            VALUES (:permission_code, :description)
            ON CONFLICT (permission_code) DO UPDATE
            SET description = EXCLUDED.description
            """
        ),
        {"permission_code": _PERMISSION, "description": _CATALOG_DESCRIPTION},
    )
    conn.execute(
        sa.text(
            """
            INSERT INTO admin_role_permissions (role_id, permission_code)
            SELECT ar.role_id, :permission_code
            FROM admin_roles ar
            WHERE ar.role IN ('SUPER_ADMIN', 'PLANT_ADMIN')
              AND ar.is_active IS TRUE
            ON CONFLICT DO NOTHING
            """
        ),
        {"permission_code": _PERMISSION},
    )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text(
            "DELETE FROM admin_role_permissions WHERE permission_code = :p"
        ),
        {"p": _PERMISSION},
    )
    conn.execute(
        sa.text("DELETE FROM admin_permissions WHERE permission_code = :p"),
        {"p": _PERMISSION},
    )
    op.drop_table("lecture_attendance")
    op.drop_table("timetable_slots")
    op.drop_table("academic_classes")
