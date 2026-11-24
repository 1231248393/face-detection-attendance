import clsx from "clsx";

import type {
  AttendanceRowItem,
  LectureAttendanceResult,
  LectureSessionItem,
  TimetableSlotItem,
  WeeklyTimetableResult,
} from "../../api/adminApi";
import { formatCapturedAt } from "../../api/adminApi";

const DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri"] as const;

export type LectureAttendancePanelProps = {
  needsPlant: boolean;
  workspaceLabel: string | null;
  sessionDate: string;
  onSessionDateChange: (value: string) => void;
  timetable: WeeklyTimetableResult | null;
  sessions: LectureSessionItem[];
  selectedSlotId: string | null;
  onSelectSlot: (slotId: string) => void;
  selectedSession: LectureSessionItem | null;
  attendance: LectureAttendanceResult | null;
  loading: boolean;
  attendanceLoading: boolean;
};

function typeBadge(type: string): string {
  if (type === "P") return "Lab 2hr";
  if (type === "T") return "Tutorial 1hr";
  return "Lecture 1hr";
}

function statusClass(status: string): string {
  if (status === "PRESENT") return "bg-primary/10 text-primary";
  if (status === "LATE") return "bg-sky-50 text-sky-900";
  if (status === "INCOMPLETE") return "bg-orange-50 text-orange-800";
  if (status === "ABSENT") return "bg-red-50 text-red-800";
  return "bg-secondary text-text-muted";
}

function slotLabel(slot: TimetableSlotItem | LectureSessionItem): string {
  const periods =
    slot.periodStart === slot.periodEnd
      ? `P${slot.periodStart}`
      : `P${slot.periodStart}–P${slot.periodEnd}`;
  const batch = slot.batchCode ? ` · ${slot.batchCode}` : "";
  return `${slot.subjectCode} ${slot.sessionType} · ${periods}${batch}`;
}

export function LectureAttendancePanel({
  needsPlant,
  workspaceLabel,
  sessionDate,
  onSessionDateChange,
  timetable,
  sessions,
  selectedSlotId,
  onSelectSlot,
  selectedSession,
  attendance,
  loading,
  attendanceLoading,
}: LectureAttendancePanelProps) {
  if (needsPlant) {
    return (
      <div className="rounded-xl border border-dashed border-border bg-surface px-6 py-12 text-center text-sm leading-relaxed text-text-muted">
        Select a plant workspace to view D3ECB lecture timetable and attendance.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-text">
            {timetable?.className ?? "Lecture attendance"}
          </h2>
          <p className="mt-1 text-sm text-text-muted">
            Electronics D3ECB · on-time check-in within 15 min of start · late
            until +30 min · absent after · present needs check-out by lecture end.{" "}
            {workspaceLabel ? `Plant: ${workspaceLabel}` : null}
          </p>
        </div>
        <label className="flex flex-col gap-1 text-sm font-medium text-text">
          Session date
          <input
            type="date"
            value={sessionDate}
            onChange={(event) => onSessionDateChange(event.target.value)}
            className="h-10 rounded-xl border border-border bg-surface px-3 text-sm text-text outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
          />
        </label>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <div className="rounded-[1.2rem] glass-panel-soft px-4 py-3.5">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.12em] text-text-muted">
            Sessions today
          </p>
          <p className="mt-1.5 text-2xl font-semibold text-text">
            {loading ? "…" : sessions.length}
          </p>
        </div>
        <div className="rounded-[1.2rem] glass-panel-soft px-4 py-3.5">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.12em] text-text-muted">
            Selected lecture
          </p>
          <p className="mt-1.5 truncate text-lg font-semibold text-text">
            {selectedSession ? slotLabel(selectedSession) : "—"}
          </p>
        </div>
        <div className="rounded-[1.2rem] glass-panel-soft px-4 py-3.5">
          <p className="text-[0.65rem] font-semibold uppercase tracking-[0.12em] text-text-muted">
            Marked faces
          </p>
          <p className="mt-1.5 text-2xl font-semibold text-text">
            {selectedSession ? selectedSession.totalMarked : "—"}
          </p>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.05fr)_minmax(0,1.2fr)]">
        <section className="rounded-[1.35rem] glass-panel p-4 sm:p-5">
          <h3 className="text-sm font-semibold text-text">
            Lectures on {sessionDate}
          </h3>
          <p className="mt-1 text-xs text-text-muted">
            Pick a lecture/lab to review check-in and check-out times.
          </p>
          {loading ? (
            <p className="mt-6 text-sm text-text-muted">Loading sessions…</p>
          ) : sessions.length === 0 ? (
            <p className="mt-6 text-sm text-text-muted">
              No timetable sessions for this weekday (weekend or break day).
            </p>
          ) : (
            <ul className="mt-4 space-y-2">
              {sessions.map((session) => {
                const active = session.slotId === selectedSlotId;
                return (
                  <li key={session.slotId}>
                    <button
                      type="button"
                      onClick={() => onSelectSlot(session.slotId)}
                      className={clsx(
                        "w-full rounded-xl border px-3.5 py-3 text-left transition",
                        active
                          ? "border-primary/40 bg-primary/10"
                          : "border-border bg-surface hover:bg-background",
                      )}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="text-sm font-semibold text-text">
                          {slotLabel(session)}
                        </p>
                        <span className="rounded-full bg-secondary px-2 py-0.5 text-[0.65rem] font-semibold uppercase tracking-wide text-text-muted">
                          {typeBadge(session.sessionType)}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-text-muted">
                        {session.teacherCode} · {session.roomCode} ·{" "}
                        {session.durationHours}h · present {session.presentCount} ·
                        incomplete {session.incompleteCount}
                      </p>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section className="rounded-[1.35rem] glass-panel p-4 sm:p-5">
          <h3 className="text-sm font-semibold text-text">
            Attendance detail
          </h3>
          {!selectedSlotId ? (
            <p className="mt-6 text-sm text-text-muted">
              Select a lecture to see student/teacher check-in and check-out
              times. Face scan at start and end will fill this list.
            </p>
          ) : attendanceLoading && !attendance ? (
            <p className="mt-6 text-sm text-text-muted">Loading attendance…</p>
          ) : attendance ? (
            <div className="mt-4 space-y-4">
              <div className="rounded-xl border border-border bg-background px-3.5 py-3 text-sm">
                <p className="font-semibold text-text">
                  {attendance.subjectName} ({attendance.subjectCode}{" "}
                  {attendance.sessionType})
                </p>
                <p className="mt-1 text-text-muted">
                  {attendance.teacherCode} · {attendance.roomCode}
                  {attendance.batchCode ? ` · ${attendance.batchCode}` : ""} ·{" "}
                  {attendance.durationHours}h
                </p>
                <p className="mt-2 text-xs text-text-muted">
                  Present {attendance.summary.PRESENT ?? 0} · Late{" "}
                  {attendance.summary.LATE ?? 0} · Incomplete{" "}
                  {attendance.summary.INCOMPLETE ?? 0} · Absent{" "}
                  {attendance.summary.ABSENT ?? 0}
                </p>
              </div>
              {attendance.rows.length === 0 ? (
                <p className="text-sm text-text-muted">
                  No face check-ins yet for this lecture. When students/teachers
                  scan at start and end, rows appear here with times and status.
                </p>
              ) : (
                <AttendanceTable rows={attendance.rows} />
              )}
            </div>
          ) : null}
        </section>
      </div>

      {timetable ? <WeeklyTimetableGrid timetable={timetable} /> : null}
    </div>
  );
}

function AttendanceTable({ rows }: { rows: AttendanceRowItem[] }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-border">
      <table className="min-w-full text-left text-sm">
        <thead className="bg-secondary text-xs uppercase tracking-wide text-text-muted">
          <tr>
            <th className="px-3 py-2.5 font-semibold">Student ID</th>
            <th className="px-3 py-2.5 font-semibold">Check-in</th>
            <th className="px-3 py-2.5 font-semibold">Check-out</th>
            <th className="px-3 py-2.5 font-semibold">Duration</th>
            <th className="px-3 py-2.5 font-semibold">Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.attendanceId} className="border-t border-border">
              <td className="px-3 py-2.5 font-medium text-text">
                {row.employeeId}
              </td>
              <td className="px-3 py-2.5 text-text-muted">
                {row.checkInAt ? formatCapturedAt(row.checkInAt) : "—"}
              </td>
              <td className="px-3 py-2.5 text-text-muted">
                {row.checkOutAt ? formatCapturedAt(row.checkOutAt) : "—"}
              </td>
              <td className="px-3 py-2.5 text-text-muted">
                {row.durationMinutes != null ? `${row.durationMinutes} min` : "—"}
              </td>
              <td className="px-3 py-2.5">
                <span
                  className={clsx(
                    "rounded-full px-2 py-0.5 text-xs font-semibold",
                    statusClass(row.status),
                  )}
                >
                  {row.status}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function WeeklyTimetableGrid({
  timetable,
}: {
  timetable: WeeklyTimetableResult;
}) {
  const byDay = DAY_LABELS.map((_, day) =>
    timetable.slots.filter((slot) => slot.dayOfWeek === day),
  );

  return (
    <section className="rounded-[1.35rem] glass-panel p-4 sm:p-5">
      <h3 className="text-sm font-semibold text-text">Weekly timetable</h3>
      <p className="mt-1 text-xs text-text-muted">
        Seeded from GNDEC Electronics D3ECB. Period 4 is break.
      </p>
      <div className="mt-4 grid gap-3 lg:grid-cols-5">
        {DAY_LABELS.map((label, day) => (
          <div
            key={label}
            className="rounded-xl border border-border bg-background p-3"
          >
            <p className="text-xs font-semibold uppercase tracking-wide text-primary">
              {label}
            </p>
            <ul className="mt-2 space-y-2">
              {byDay[day].length === 0 ? (
                <li className="text-xs text-text-muted">No classes</li>
              ) : (
                byDay[day].map((slot) => (
                  <li
                    key={slot.slotId}
                    className="rounded-lg border border-border/80 bg-surface px-2 py-1.5 text-[0.7rem] leading-snug text-text"
                  >
                    <span className="font-semibold">
                      {slot.subjectCode} {slot.sessionType}
                    </span>
                    <br />
                    P{slot.periodStart}
                    {slot.periodEnd !== slot.periodStart
                      ? `–P${slot.periodEnd}`
                      : ""}{" "}
                    · {slot.durationHours}h
                    <br />
                    {slot.teacherCode} · {slot.roomCode}
                    {slot.batchCode ? (
                      <>
                        <br />
                        {slot.batchCode}
                      </>
                    ) : null}
                  </li>
                ))
              )}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}
