import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import {
  getWeeklyTimetable,
  isAdminApiError,
  listAcademicClasses,
  listLectureAttendance,
  listLectureSessions,
  type AdminSession,
  type LectureSessionItem,
} from "../api/adminApi";
import { formatAdminError } from "../lib/formatAdminError";
import { adminQueryKeys } from "../lib/queryKeys";
import { useToast } from "../components/toast/ToastProvider";

function todayLocalISO(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export type UseLectureAttendanceArgs = {
  session: AdminSession | null;
  workspacePlantId: string | null;
  enabled: boolean;
  onAuthFailure: (error: unknown) => boolean;
};

export function useLectureAttendance({
  session,
  workspacePlantId,
  enabled,
  onAuthFailure,
}: UseLectureAttendanceArgs) {
  const toast = useToast();
  const token = session?.adminSessionToken ?? "";
  const plantId = workspacePlantId ?? "";
  const needsPlant = !workspacePlantId;

  const [sessionDate, setSessionDate] = useState(todayLocalISO);
  const [selectedClassId, setSelectedClassId] = useState<string | null>(null);
  const [selectedSlotId, setSelectedSlotId] = useState<string | null>(null);
  const [toastedAt, setToastedAt] = useState(0);

  const classesQuery = useQuery({
    queryKey: adminQueryKeys.academicClasses(token, plantId),
    enabled: enabled && Boolean(token) && Boolean(plantId),
    queryFn: async () => listAcademicClasses(token, plantId),
  });

  const classId =
    selectedClassId ??
    classesQuery.data?.find((row) => row.classCode === "D3ECB")?.classId ??
    classesQuery.data?.[0]?.classId ??
    null;

  const timetableQuery = useQuery({
    queryKey: adminQueryKeys.weeklyTimetable(token, plantId, classId ?? ""),
    enabled: enabled && Boolean(token) && Boolean(plantId) && Boolean(classId),
    queryFn: async () => getWeeklyTimetable(token, plantId, classId!),
  });

  const sessionsQuery = useQuery({
    queryKey: adminQueryKeys.lectureSessions(
      token,
      plantId,
      classId ?? "",
      sessionDate,
    ),
    enabled: enabled && Boolean(token) && Boolean(plantId) && Boolean(classId),
    queryFn: async () => listLectureSessions(token, plantId, classId!, sessionDate),
  });

  const attendanceQuery = useQuery({
    queryKey: adminQueryKeys.lectureAttendance(
      token,
      plantId,
      classId ?? "",
      selectedSlotId ?? "",
      sessionDate,
    ),
    enabled:
      enabled &&
      Boolean(token) &&
      Boolean(plantId) &&
      Boolean(classId) &&
      Boolean(selectedSlotId),
    queryFn: async () =>
      listLectureAttendance(
        token,
        plantId,
        classId!,
        selectedSlotId!,
        sessionDate,
      ),
  });

  useEffect(() => {
    const err =
      classesQuery.error ||
      timetableQuery.error ||
      sessionsQuery.error ||
      attendanceQuery.error;
    const updatedAt = Math.max(
      classesQuery.errorUpdatedAt,
      timetableQuery.errorUpdatedAt,
      sessionsQuery.errorUpdatedAt,
      attendanceQuery.errorUpdatedAt,
    );
    if (!err || onAuthFailure(err) || updatedAt === toastedAt) {
      return;
    }
    const formatted = formatAdminError(err, "Could not load lecture attendance.");
    if (
      !isAdminApiError(err) ||
      (err.httpStatus !== 401 && err.httpStatus !== 403)
    ) {
      toast.error(formatted.title, formatted.description);
    }
    setToastedAt(updatedAt);
  }, [
    attendanceQuery.error,
    attendanceQuery.errorUpdatedAt,
    classesQuery.error,
    classesQuery.errorUpdatedAt,
    onAuthFailure,
    sessionsQuery.error,
    sessionsQuery.errorUpdatedAt,
    timetableQuery.error,
    timetableQuery.errorUpdatedAt,
    toast,
    toastedAt,
  ]);

  useEffect(() => {
    setSelectedSlotId(null);
  }, [sessionDate, classId]);

  const selectedSession: LectureSessionItem | null =
    sessionsQuery.data?.sessions.find((row) => row.slotId === selectedSlotId) ??
    null;

  return {
    needsPlant,
    sessionDate,
    setSessionDate,
    classes: classesQuery.data ?? [],
    classId,
    setSelectedClassId,
    timetable: timetableQuery.data ?? null,
    sessions: sessionsQuery.data?.sessions ?? [],
    selectedSlotId,
    setSelectedSlotId,
    selectedSession,
    attendance: attendanceQuery.data ?? null,
    loading:
      classesQuery.isLoading ||
      timetableQuery.isLoading ||
      sessionsQuery.isLoading,
    attendanceLoading: attendanceQuery.isFetching,
    refresh: async () => {
      await Promise.all([
        classesQuery.refetch(),
        timetableQuery.refetch(),
        sessionsQuery.refetch(),
        selectedSlotId ? attendanceQuery.refetch() : Promise.resolve(),
      ]);
    },
  };
}
