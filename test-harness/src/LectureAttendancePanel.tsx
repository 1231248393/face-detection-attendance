import { useCallback, useEffect, useState, type RefObject } from "react";

import { isFaceAuthApiError, type FaceAuthSDK } from "@ascentia/face-auth-sdk";

import { kioskStyles as styles } from "./kioskStyles";

const CLASS_CODE = "D3ECB";

type AttendanceEvent = "CHECK_IN" | "CHECK_OUT";

type LectureSession = {
  slotId: string;
  sessionDate: string;
  dayLabel: string;
  periodStart: number;
  periodEnd: number;
  durationHours: number;
  subjectCode: string;
  subjectName: string;
  sessionType: "L" | "P" | "T";
  batchCode: string | null;
  teacherCode: string;
  roomCode: string;
};

type MarkResult = {
  success: boolean;
  authenticated: boolean;
  event: AttendanceEvent;
  employeeId: string;
  subjectCode: string;
  subjectName: string;
  status: string | null;
  checkInAt: string | null;
  checkOutAt: string | null;
  durationMinutes: number | null;
  message: string;
};

function todayLocalISO(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function sessionLabel(session: LectureSession): string {
  const periods =
    session.periodStart === session.periodEnd
      ? `P${session.periodStart}`
      : `P${session.periodStart}–P${session.periodEnd}`;
  const batch = session.batchCode ? ` · ${session.batchCode}` : "";
  return `${session.subjectCode} ${session.sessionType} · ${periods}${batch}`;
}

type Props = {
  sdkRef: RefObject<FaceAuthSDK | null>;
  apiBaseUrl: string | undefined;
  disabled: boolean;
  onBusyChange: (busy: boolean) => void;
};

export function LectureAttendancePanel({
  sdkRef,
  apiBaseUrl,
  disabled,
  onBusyChange,
}: Props) {
  const [studentId, setStudentId] = useState("");
  const [sessionDate, setSessionDate] = useState(todayLocalISO);
  const [sessions, setSessions] = useState<LectureSession[]>([]);
  const [selectedSlotId, setSelectedSlotId] = useState<string | null>(null);
  const [event, setEvent] = useState<AttendanceEvent>("CHECK_IN");
  const [loadingSessions, setLoadingSessions] = useState(false);
  const [status, setStatus] = useState("Select a lecture, then Check in or Check out.");
  const [result, setResult] = useState<MarkResult | null>(null);

  const loadSessions = useCallback(async () => {
    if (!apiBaseUrl?.trim()) {
      setStatus("API is not configured.");
      return;
    }
    setLoadingSessions(true);
    try {
      const params = new URLSearchParams({
        classCode: CLASS_CODE,
        date: sessionDate,
      });
      const response = await fetch(`${apiBaseUrl}/lectures/sessions?${params}`);
      if (!response.ok) {
        const body = (await response.json().catch(() => null)) as {
          detail?: string;
        } | null;
        throw new Error(body?.detail || `Failed to load lectures (${response.status})`);
      }
      const data = (await response.json()) as { sessions: LectureSession[] };
      setSessions(data.sessions ?? []);
      setSelectedSlotId((prev) => {
        if (prev && data.sessions?.some((row) => row.slotId === prev)) {
          return prev;
        }
        return data.sessions?.[0]?.slotId ?? null;
      });
      if (!data.sessions?.length) {
        setStatus(`No lectures for ${CLASS_CODE} on ${sessionDate}.`);
      } else {
        setStatus("Enrolled students only — face check-in at start, check-out at end.");
      }
    } catch (error) {
      setSessions([]);
      setSelectedSlotId(null);
      setStatus(error instanceof Error ? error.message : "Could not load lectures.");
    } finally {
      setLoadingSessions(false);
    }
  }, [apiBaseUrl, sessionDate]);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  const selectedSession =
    sessions.find((row) => row.slotId === selectedSlotId) ?? null;

  const runAttendance = async (nextEvent: AttendanceEvent) => {
    const sdk = sdkRef.current;
    if (!sdk || disabled) {
      return;
    }
    const id = studentId.trim();
    if (!id) {
      setStatus("Student ID is required.");
      setResult(null);
      return;
    }
    if (!selectedSlotId || !selectedSession) {
      setStatus("Select a lecture first.");
      setResult(null);
      return;
    }
    if (!apiBaseUrl?.trim()) {
      setStatus("API is not configured.");
      return;
    }

    setEvent(nextEvent);
    onBusyChange(true);
    setResult(null);
    setStatus(
      nextEvent === "CHECK_IN"
        ? "Check-in: look at camera…"
        : "Check-out: look at camera…",
    );

    try {
      const capture = await sdk.captureFace();
      const form = new FormData();
      form.append("employee_id", id);
      form.append("slot_id", selectedSlotId);
      form.append("date", sessionDate);
      form.append("event", nextEvent);
      form.append("image", capture.blob, "face.jpg");

      const response = await fetch(`${apiBaseUrl}/lectures/attendance`, {
        method: "POST",
        body: form,
      });
      const body = (await response.json().catch(() => null)) as
        | MarkResult
        | { detail?: string; code?: string }
        | null;

      if (!response.ok) {
        const detail =
          body && "detail" in body && body.detail
            ? `${body.detail}${body.code ? ` (${body.code})` : ""}`
            : `Attendance failed (${response.status})`;
        setStatus(detail);
        return;
      }

      const marked = body as MarkResult;
      setResult(marked);
      setStatus(marked.message);
    } catch (error) {
      setResult(null);
      if (isFaceAuthApiError(error)) {
        setStatus(`${error.detail} (${error.code})`);
      } else if (
        error instanceof Error &&
        (error as Error & { code?: string }).code === "CANCELLED"
      ) {
        setStatus("Capture cancelled.");
      } else {
        setStatus(error instanceof Error ? error.message : "Attendance failed.");
      }
    } finally {
      onBusyChange(false);
    }
  };

  return (
    <>
      <label style={styles.label} htmlFor="session-date">
        Date
      </label>
      <input
        id="session-date"
        type="date"
        style={styles.input}
        value={sessionDate}
        onChange={(event) => setSessionDate(event.target.value)}
        disabled={disabled}
      />

      <label style={styles.label} htmlFor="lecture-select">
        Lecture / Lab
      </label>
      <select
        id="lecture-select"
        style={styles.input}
        value={selectedSlotId ?? ""}
        onChange={(event) => setSelectedSlotId(event.target.value || null)}
        disabled={disabled || loadingSessions || sessions.length === 0}
      >
        {sessions.length === 0 ? (
          <option value="">No sessions</option>
        ) : (
          sessions.map((session) => (
            <option key={session.slotId} value={session.slotId}>
              {sessionLabel(session)} · {session.teacherCode} · {session.roomCode} ·{" "}
              {session.durationHours}h
            </option>
          ))
        )}
      </select>

      {selectedSession ? (
        <p style={styles.meta}>
          {selectedSession.subjectName} ·{" "}
          {selectedSession.sessionType === "P" ? "Lab 2hr" : "1hr"} ·{" "}
          {selectedSession.teacherCode} · {selectedSession.roomCode}
        </p>
      ) : null}

      <label style={styles.label} htmlFor="attendance-student-id">
        Student ID
      </label>
      <input
        id="attendance-student-id"
        style={styles.input}
        value={studentId}
        onChange={(event) => setStudentId(event.target.value)}
        placeholder="Enter Student ID"
        autoComplete="off"
        disabled={disabled}
      />

      <div style={styles.actions}>
        <button
          type="button"
          style={{
            ...styles.primary,
            opacity: disabled ? 0.7 : 1,
            cursor: disabled ? "wait" : "pointer",
          }}
          disabled={disabled || !selectedSlotId}
          onClick={() => void runAttendance("CHECK_IN")}
        >
          {disabled && event === "CHECK_IN" ? "Scanning…" : "Check in (start)"}
        </button>
        <button
          type="button"
          style={{
            ...styles.secondary,
            opacity: disabled ? 0.7 : 1,
            cursor: disabled ? "wait" : "pointer",
          }}
          disabled={disabled || !selectedSlotId}
          onClick={() => void runAttendance("CHECK_OUT")}
        >
          {disabled && event === "CHECK_OUT" ? "Scanning…" : "Check out (end)"}
        </button>
      </div>

      {result ? (
        <div
          style={{
            ...styles.resultBadge,
            ...(result.success ? styles.resultSuccess : styles.resultDenied),
          }}
          role="status"
        >
          <strong>
            {result.success ? "Recorded" : "Not recorded"} · {result.event}
          </strong>
          <span>
            {result.subjectCode} · Student {result.employeeId}
            {result.status ? ` · ${result.status}` : ""}
          </span>
          {result.durationMinutes != null ? (
            <span>Duration: {result.durationMinutes} min</span>
          ) : null}
        </div>
      ) : null}

      <p style={styles.status} role="status" aria-live="polite">
        {status}
      </p>
    </>
  );
}
