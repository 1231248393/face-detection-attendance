"""Allow LATE lecture attendance status."""

from typing import Sequence, Union

from alembic import op

revision: str = "20261030_0016"
down_revision: Union[str, Sequence[str], None] = "20261029_0015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_lecture_attendance_status",
        "lecture_attendance",
        type_="check",
    )
    op.create_check_constraint(
        "ck_lecture_attendance_status",
        "lecture_attendance",
        "status IN ('PRESENT', 'LATE', 'INCOMPLETE', 'ABSENT', 'PARTIAL')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_lecture_attendance_status",
        "lecture_attendance",
        type_="check",
    )
    op.create_check_constraint(
        "ck_lecture_attendance_status",
        "lecture_attendance",
        "status IN ('PRESENT', 'INCOMPLETE', 'ABSENT', 'PARTIAL')",
    )
