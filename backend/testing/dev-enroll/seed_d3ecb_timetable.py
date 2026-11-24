#!/usr/bin/env python3
"""Seed GNDEC Electronics D3ECB weekly timetable (1hr L/T, 2hr labs).

Usage (from backend/ with venv):

  python testing/dev-enroll/seed_d3ecb_timetable.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select

from app.database.models.academic_class import AcademicClass
from app.database.models.plant import Plant
from app.database.models.timetable_slot import TimetableSlot
from app.database.session import SessionLocal

# day_of_week: 0=Mon .. 4=Fri
# (day, period_start, period_end, subject_code, subject_name, type, batch, teacher, room)
SLOTS: list[tuple[int, int, int, str, str, str, str | None, str, str]] = [
    # Monday
    (0, 1, 1, "EMW", "Electromagnetic Waves", "L", None, "CJ", "F105"),
    (0, 2, 3, "DT lab", "Digital Techniques Lab", "P", "D3ECB1", "CJ", "MP/L"),
    (0, 2, 3, "DSP lab", "DSP Lab", "P", "D3ECB2", "HLK", "EDA/L"),
    # P-type always treated as 2hr in attendance clock (see lecture_attendance service)
    (0, 5, 5, "MPD", "Mini Project / Design", "P", "D3ECB1", "MR", "G6"),
    (0, 5, 5, "MPD", "Mini Project / Design", "P", "D3ECB2", "NS", "G7"),
    (0, 5, 5, "MPD", "Mini Project / Design", "P", "D3ECB3", "DS", "MWR/L"),
    (0, 6, 6, "EP&S", "Engineering Physics & Soft Skills", "L", None, "JJK(ME)", "F105"),
    (0, 7, 7, "ADCS", "ADCS Tutorial", "T", "D3ECB1", "GPK", "COMM/L"),
    (0, 7, 7, "MPMC", "MPMC Tutorial", "T", "D3ECB2", "SMM", "G6"),
    (0, 8, 8, "VLSI", "VLSI Design E1 Tutorial", "T", "D3ECB1", "KPK", "F105"),
    (0, 8, 8, "IPCV", "IPCV E1 Tutorial", "T", "D3ECB2", "CJ", "G6"),
    # Tuesday
    (1, 1, 1, "DSP", "Digital Signal Processing", "L", None, "DS", "F105"),
    (1, 2, 2, "EMW", "Electromagnetic Waves", "L", None, "CJ", "F105"),
    (1, 3, 3, "ADCS", "Analog & Digital Communication Systems", "L", None, "GPK", "F105"),
    (1, 5, 5, "MPMC", "Microprocessors & Microcontrollers", "L", None, "SMM", "F105"),
    (1, 6, 6, "EP&S", "Engineering Physics & Soft Skills", "L", None, "JJK(ME)", "F105"),
    (1, 7, 8, "DSP lab", "DSP Lab", "P", "D3ECB1", "DS", "EDA/L"),
    (1, 7, 8, "ADCS", "ADCS Practical", "P", "D3ECB2", "GPK", "COMM/L"),
    # Wednesday
    (2, 1, 1, "MPMC", "Microprocessors & Microcontrollers", "L", None, "SMM", "F105"),
    (2, 2, 2, "ADCS", "Analog & Digital Communication Systems", "L", None, "GPK", "F105"),
    (2, 3, 3, "DSP", "Digital Signal Processing", "L", None, "DS", "F105"),
    (2, 5, 5, "VLSI", "VLSI Design E1", "L", "D3ECB1", "KPK", "F104"),
    (2, 5, 5, "IPCV", "IPCV E1", "L", "D3ECB2", "CJ", "G6"),
    (2, 6, 7, "MPMC lab", "MPMC Lab", "P", "D3ECB1", "SMM", "MP/L"),
    (2, 6, 6, "EMW", "EMW Tutorial", "T", "D3ECB2", "CJ", "G6"),
    (2, 7, 7, "ADCS", "ADCS Tutorial", "T", "D3ECB2", "GPK", "F105"),
    (2, 8, 8, "DMP", "DMP Lecture", "L", None, "CE2", "F105"),
    # Thursday
    (3, 1, 2, "ADCS", "ADCS Practical", "P", "D3ECB1", "GPK", "COMM/L"),
    (3, 1, 2, "MPMC lab", "MPMC Lab", "P", "D3ECB2", "SMM", "MP/L"),
    (3, 3, 3, "VLSI", "VLSI Design E1", "L", "D3ECB1", "KPK", "F104"),
    (3, 3, 3, "IPCV", "IPCV E1", "L", "D3ECB2", "CJ", "TI/L"),
    (3, 5, 5, "MPMC", "MPMC Tutorial", "T", "D3ECB1", "SMM", "G7"),
    (3, 5, 6, "DT lab", "Digital Techniques Lab", "P", "D3ECB2", "KPK", "MP/L"),
    (3, 6, 6, "EMW", "EMW Tutorial", "T", "D3ECB1", "CJ", "F104"),
    # Friday
    (4, 1, 1, "ADCS", "Analog & Digital Communication Systems", "L", None, "GPK", "F105"),
    (4, 2, 2, "EMW", "Electromagnetic Waves", "L", None, "CJ", "F105"),
    (4, 3, 3, "DSP", "Digital Signal Processing", "L", None, "DS", "F105"),
    (4, 5, 5, "VLSI", "VLSI Design E1", "L", "D3ECB1", "KPK", "F104"),
    (4, 5, 5, "IPCV", "IPCV E1", "L", "D3ECB2", "CJ", "G7"),
    (4, 6, 6, "MPMC", "Microprocessors & Microcontrollers", "L", None, "SMM", "F105"),
    (4, 7, 7, "EP&S", "Engineering Physics & Soft Skills", "L", None, "JJK(ME)", "F105"),
    (4, 8, 8, "DMP", "DMP Lecture", "L", None, "CE2", "F105"),
]


def main() -> int:
    db = SessionLocal()
    try:
        plant = db.scalar(select(Plant).where(Plant.plant_code == "DEV01"))
        if plant is None:
            plant = db.scalar(select(Plant).order_by(Plant.created_at).limit(1))
        if plant is None:
            print("No plant found. Run seed_super_admin.py / seed_admin.py first.")
            return 1

        academic = db.scalar(
            select(AcademicClass).where(
                AcademicClass.plant_id == plant.plant_id,
                AcademicClass.class_code == "D3ECB",
            )
        )
        if academic is None:
            academic = AcademicClass(
                plant_id=plant.plant_id,
                class_code="D3ECB",
                class_name="Electronics D3ECB — GNDEC Ludhiana",
                is_active=True,
            )
            db.add(academic)
            db.flush()
            print(f"Created class D3ECB ({academic.class_id})")
        else:
            # Replace slots for a clean re-seed
            for old in list(academic.slots):
                db.delete(old)
            db.flush()
            print(f"Refreshing timetable for existing D3ECB ({academic.class_id})")

        for (
            dow,
            p_start,
            p_end,
            subject_code,
            subject_name,
            session_type,
            batch,
            teacher,
            room,
        ) in SLOTS:
            db.add(
                TimetableSlot(
                    class_id=academic.class_id,
                    day_of_week=dow,
                    period_start=p_start,
                    period_end=p_end,
                    subject_code=subject_code,
                    subject_name=subject_name,
                    session_type=session_type,
                    batch_code=batch,
                    teacher_code=teacher,
                    room_code=room,
                    is_active=True,
                )
            )

        db.commit()
        print(f"Seeded {len(SLOTS)} timetable slots for D3ECB on plant {plant.plant_code}.")
        print("Lectures = 1hr · Labs (P spanning 2 periods) = 2hr · Period 4 = break.")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
