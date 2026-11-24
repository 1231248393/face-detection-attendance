"""Drop PARTIAL lecture attendance status; migrate rows to LATE."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261030_0017"
down_revision: Union[str, Sequence[str], None] = "20261030_0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE lecture_attendance SET status = 'LATE' WHERE status = 'PARTIAL'"
        )
    )
    op.drop_constraint(
        "ck_lecture_attendance_status",
        "lecture_attendance",
        type_="check",
    )
    op.create_check_constraint(
        "ck_lecture_attendance_status",
        "lecture_attendance",
        "status IN ('PRESENT', 'LATE', 'INCOMPLETE', 'ABSENT')",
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
        "status IN ('PRESENT', 'LATE', 'INCOMPLETE', 'ABSENT', 'PARTIAL')",
    )
