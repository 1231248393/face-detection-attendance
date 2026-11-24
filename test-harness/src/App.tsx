import { useEffect, useRef, useState } from "react";

import {
  createFaceAuthSDK,
  type CapturePhase,
  type FaceAuthSDK,
} from "@ascentia/face-auth-sdk";

import { FaceEnrollmentPanel } from "./FaceEnrollmentPanel";
import { LectureAttendancePanel } from "./LectureAttendancePanel";
import {
  BRAND_LOGO_SRC,
  BRAND_NAME,
  kioskStyles as styles,
} from "./kioskStyles";

type KioskTab = "enroll" | "attendance";

/**
 * GNE kiosk — face enrollment (admin approve/reject) + lecture check-in/out.
 */
export function App() {
  const sdkRef = useRef<FaceAuthSDK | null>(null);
  const [tab, setTab] = useState<KioskTab>("enroll");
  const [busy, setBusy] = useState(false);
  const [phase, setPhase] = useState<CapturePhase>("idle");

  const apiBaseUrl =
    (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim() ||
    (import.meta.env.DEV ? "/api" : undefined);

  useEffect(() => {
    const sdk = createFaceAuthSDK({
      apiBaseUrl,
      title: "GNE face attendance",
      onPhaseChange: setPhase,
    });
    sdkRef.current = sdk;
    return () => {
      void sdk.destroy();
      sdkRef.current = null;
    };
  }, [apiBaseUrl]);

  const subtitle =
    tab === "enroll"
      ? "New student? Enroll your face here — admin approves in the portal."
      : "D3ECB lecture check-in & check-out (enrolled students only).";

  return (
    <div style={styles.page}>
      <main style={styles.card}>
        <header style={styles.header}>
          <img
            src={BRAND_LOGO_SRC}
            alt={BRAND_NAME}
            width={143}
            height={200}
            style={styles.logo}
          />
          <h1 style={styles.title}>{BRAND_NAME}</h1>
          <p style={styles.subtitle}>{subtitle}</p>
        </header>

        <nav style={styles.tabs} aria-label="Kiosk mode">
          <button
            type="button"
            style={{
              ...styles.tab,
              ...(tab === "enroll" ? styles.tabActive : {}),
              opacity: busy ? 0.6 : 1,
            }}
            disabled={busy}
            onClick={() => setTab("enroll")}
          >
            Face enrollment
          </button>
          <button
            type="button"
            style={{
              ...styles.tab,
              ...(tab === "attendance" ? styles.tabActive : {}),
              opacity: busy ? 0.6 : 1,
            }}
            disabled={busy}
            onClick={() => setTab("attendance")}
          >
            Lecture attendance
          </button>
        </nav>

        {tab === "enroll" ? (
          <FaceEnrollmentPanel
            sdkRef={sdkRef}
            disabled={busy}
            onBusyChange={setBusy}
            phase={phase}
          />
        ) : (
          <LectureAttendancePanel
            sdkRef={sdkRef}
            apiBaseUrl={apiBaseUrl}
            disabled={busy}
            onBusyChange={setBusy}
          />
        )}

        {busy && phase !== "idle" ? (
          <p style={{ ...styles.status, fontSize: 12 }} aria-live="polite">
            Camera: {phase.replace(/_/g, " ")}
          </p>
        ) : null}
      </main>
    </div>
  );
}
