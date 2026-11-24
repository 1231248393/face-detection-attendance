import { useState, type RefObject } from "react";

import {
  isFaceAuthApiError,
  type CapturePhase,
  type FaceAuthSDK,
} from "@ascentia/face-auth-sdk";

import { kioskStyles as styles } from "./kioskStyles";

type Props = {
  sdkRef: RefObject<FaceAuthSDK | null>;
  disabled: boolean;
  onBusyChange: (busy: boolean) => void;
  phase: CapturePhase;
};

/**
 * New student face enrollment (Path A): scan → pick plant → submit PENDING request.
 * Admin approves or rejects at http://localhost:5174 → Review.
 */
export function FaceEnrollmentPanel({
  sdkRef,
  disabled,
  onBusyChange,
  phase,
}: Props) {
  const [studentId, setStudentId] = useState("");
  const [status, setStatus] = useState(
    "Enter Student ID, then enroll your face. Admin must approve before lecture attendance works.",
  );
  const [banner, setBanner] = useState<"success" | "denied" | "info" | null>(null);
  const [bannerText, setBannerText] = useState("");

  const runEnrollment = async () => {
    const sdk = sdkRef.current;
    if (!sdk || disabled) {
      return;
    }
    const id = studentId.trim();
    if (!id) {
      setStatus("Student ID is required.");
      setBanner(null);
      return;
    }

    onBusyChange(true);
    setBanner(null);
    setStatus("Look at the camera — follow blink prompts…");

    try {
      const outcome = await sdk.authenticateOrRegister(id);

      if (outcome.outcome === "authenticated") {
        setBanner("success");
        setBannerText(
          `Face verified for ${outcome.employeeId}. You can use Lecture attendance now.`,
        );
        setStatus("Already enrolled and active.");
        return;
      }

      if (outcome.outcome === "denied") {
        setBanner("denied");
        setBannerText("Face did not match this Student ID.");
        setStatus("Try again or contact admin.");
        return;
      }

      if (outcome.outcome === "registered") {
        const reg = outcome.registration;
        setBanner("info");
        setBannerText(
          `Enrollment submitted for ${reg.employeeId} (${reg.status}). ` +
            "Wait for admin approval on the Admin Portal → Review.",
        );
        setStatus(`Request ID: ${reg.requestId}`);
        return;
      }

      setBanner("success");
      setBannerText("Admin kiosk session finished.");
      setStatus("Admin enroll session ended.");
    } catch (error) {
      setBanner("denied");
      if (isFaceAuthApiError(error)) {
        setBannerText(`${error.detail} (${error.code})`);
        setStatus("Enrollment failed.");
      } else if (
        error instanceof Error &&
        (error as Error & { code?: string }).code === "CANCELLED"
      ) {
        setBannerText("Capture cancelled.");
        setStatus("Tap Enroll face to try again.");
      } else {
        setBannerText(error instanceof Error ? error.message : "Enrollment failed.");
        setStatus("Enrollment failed.");
      }
    } finally {
      onBusyChange(false);
    }
  };

  return (
    <>
      <p style={styles.meta}>
        First-time students: face scan → choose campus/plant → submit. Existing students:
        same button verifies your face if already approved.
      </p>

      <label style={styles.label} htmlFor="enroll-student-id">
        Student ID
      </label>
      <input
        id="enroll-student-id"
        style={styles.input}
        value={studentId}
        onChange={(event) => setStudentId(event.target.value)}
        placeholder="e.g. STU2026001"
        autoComplete="off"
        disabled={disabled}
      />

      <button
        type="button"
        style={{
          ...styles.fullWidthButton,
          opacity: disabled ? 0.7 : 1,
          cursor: disabled ? "wait" : "pointer",
        }}
        disabled={disabled}
        onClick={() => void runEnrollment()}
      >
        {disabled ? "Working…" : "Enroll face / Verify"}
      </button>

      {banner ? (
        <div
          style={{
            ...styles.resultBadge,
            ...(banner === "success"
              ? styles.resultSuccess
              : banner === "info"
                ? styles.resultInfo
                : styles.resultDenied),
          }}
          role="status"
        >
          {bannerText}
        </div>
      ) : null}

      <p style={styles.status} role="status" aria-live="polite">
        {status}
        {disabled && phase !== "idle" ? ` · ${phase}` : ""}
      </p>
    </>
  );
}
