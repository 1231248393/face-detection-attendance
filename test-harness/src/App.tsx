import { useEffect, useRef, useState, type CSSProperties, type FormEvent } from "react";

import {
  createFaceAuthSDK,
  isFaceAuthApiError,
  type CapturePhase,
  type FaceAuthSDK,
  type MendixAuthenticateResult,
  type RegisterResult,
} from "@ascentia/face-auth-sdk";
import { BRAND, BRAND_DERIVED } from "./brandTheme";

const BRAND_NAME = "GNE ATTENDANCE PAGE";
const BRAND_LOGO_SRC = "/brand/gne-logo.png";

/**
 * Kiosk attendance page — Student ID + Authenticate.
 */
export function App() {
  const sdkRef = useRef<FaceAuthSDK | null>(null);
  const [studentId, setStudentId] = useState("");
  const [busy, setBusy] = useState(false);
  const [phase, setPhase] = useState<CapturePhase>("idle");
  const [status, setStatus] = useState("");
  const [authResult, setAuthResult] = useState<MendixAuthenticateResult | null>(
    null,
  );
  const [registerResult, setRegisterResult] = useState<RegisterResult | null>(
    null,
  );

  const apiBaseUrl =
    (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim() ||
    (import.meta.env.DEV ? "/api" : undefined);

  useEffect(() => {
    const sdk = createFaceAuthSDK({
      apiBaseUrl,
      title: "Face authentication",
      onPhaseChange: setPhase,
    });
    sdkRef.current = sdk;

    return () => {
      void sdk.destroy();
      sdkRef.current = null;
    };
  }, [apiBaseUrl]);

  const onAuthenticate = async (event: FormEvent) => {
    event.preventDefault();
    const sdk = sdkRef.current;
    if (!sdk || busy) {
      return;
    }

    const id = studentId.trim();
    if (!id) {
      setStatus("Student ID is required.");
      setAuthResult(null);
      setRegisterResult(null);
      return;
    }

    if (!apiBaseUrl?.trim()) {
      setStatus("API is not configured.");
      setAuthResult(null);
      setRegisterResult(null);
      return;
    }

    setBusy(true);
    setAuthResult(null);
    setRegisterResult(null);
    setStatus("Opening camera…");

    try {
      const outcome = await sdk.authenticateOrRegister(id);

      if (outcome.outcome === "authenticated") {
        setAuthResult({
          employeeId: outcome.employeeId,
          authenticated: true,
        });
        setStatus("Authenticated successfully.");
        return;
      }

      if (outcome.outcome === "denied") {
        setAuthResult({
          employeeId: outcome.employeeId,
          authenticated: false,
        });
        setStatus("Face did not match. Access denied.");
        return;
      }

      if (outcome.outcome === "registered") {
        setRegisterResult(outcome.registration);
        setStatus(
          `${outcome.registration.message} (status: ${outcome.registration.status})`,
        );
        return;
      }

      if (outcome.outcome === "admin_kiosk_session_completed") {
        setStatus("Admin enrollment session completed.");
        return;
      }
    } catch (error) {
      setAuthResult(null);
      setRegisterResult(null);

      if (isFaceAuthApiError(error)) {
        setStatus(`${error.detail} (${error.code})`);
      } else if (
        error instanceof Error &&
        (error as Error & { code?: string }).code === "CANCELLED"
      ) {
        setStatus("Cancelled.");
      } else {
        const message =
          error instanceof Error ? error.message : "Authentication failed.";
        setStatus(message);
      }
    } finally {
      setBusy(false);
    }
  };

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
        </header>

        <form style={styles.form} onSubmit={onAuthenticate}>
          <label style={styles.label} htmlFor="student-id">
            Student ID
          </label>
          <input
            id="student-id"
            style={styles.input}
            value={studentId}
            onChange={(event) => setStudentId(event.target.value)}
            placeholder="Enter Student ID"
            autoComplete="off"
            disabled={busy}
          />

          <button
            type="submit"
            style={{
              ...styles.primary,
              opacity: busy ? 0.7 : 1,
              cursor: busy ? "wait" : "pointer",
            }}
            disabled={busy}
          >
            {busy ? "Working…" : "Authenticate"}
          </button>
        </form>

        {authResult && (
          <div
            style={{
              ...styles.resultBadge,
              ...(authResult.authenticated
                ? styles.resultSuccess
                : styles.resultDenied),
            }}
            role="status"
            aria-live="polite"
          >
            <strong>
              {authResult.authenticated ? "Authenticated" : "Denied"}
            </strong>
            <span>Student ID: {authResult.employeeId}</span>
          </div>
        )}

        {registerResult && (
          <div
            style={{
              ...styles.resultBadge,
              ...styles.resultPending,
            }}
            role="status"
            aria-live="polite"
          >
            <strong>Registration: {registerResult.status}</strong>
            <span>Student ID: {registerResult.employeeId}</span>
          </div>
        )}

        {(status || phase !== "idle") && (
          <p style={styles.status} role="status" aria-live="polite">
            {status || (busy ? `Capture: ${phase}` : "")}
          </p>
        )}
      </main>
    </div>
  );
}

const styles: Record<string, CSSProperties> = {
  page: {
    minHeight: "100vh",
    margin: 0,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    boxSizing: "border-box",
    fontFamily: BRAND_DERIVED.fontFamily,
    background: `radial-gradient(circle at top left, ${BRAND_DERIVED.primaryTint} 0%, ${BRAND.background} 45%, ${BRAND.border} 100%)`,
    color: BRAND.text,
  },
  card: {
    width: "min(420px, 100%)",
    display: "flex",
    flexDirection: "column",
    gap: 16,
    padding: "28px 24px",
    borderRadius: 16,
    background: BRAND_DERIVED.panel,
    border: `1px solid ${BRAND.border}`,
    boxShadow: BRAND_DERIVED.panelShadow,
  },
  header: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: 12,
    textAlign: "center",
  },
  logo: {
    height: 88,
    width: "auto",
    objectFit: "contain",
  },
  title: {
    margin: 0,
    fontSize: 22,
    lineHeight: 1.2,
    fontWeight: 700,
    letterSpacing: "0.02em",
    color: BRAND.text,
  },
  form: {
    display: "flex",
    flexDirection: "column",
    gap: 10,
    marginTop: 4,
  },
  label: {
    fontSize: 13,
    fontWeight: 600,
    color: BRAND.text,
  },
  input: {
    border: `1px solid ${BRAND.border}`,
    borderRadius: 8,
    padding: "12px 14px",
    fontSize: 16,
    background: BRAND.background,
    color: BRAND.text,
  },
  primary: {
    border: "none",
    borderRadius: 8,
    padding: "12px 16px",
    fontSize: 15,
    fontWeight: 600,
    background: BRAND.primary,
    color: "#fff",
  },
  resultBadge: {
    display: "flex",
    flexDirection: "column",
    gap: 4,
    padding: "12px 14px",
    borderRadius: 8,
    fontSize: 14,
  },
  resultSuccess: {
    background: BRAND_DERIVED.primaryTint,
    border: `1px solid ${BRAND.primary}`,
    color: BRAND_DERIVED.primaryHover,
  },
  resultDenied: {
    background: "#fdecea",
    border: "1px solid #f5a8a0",
    color: "#8a1f17",
  },
  resultPending: {
    background: BRAND_DERIVED.secondaryTint,
    border: `1px solid ${BRAND.secondary}`,
    color: "#7a5c00",
  },
  status: {
    margin: 0,
    fontSize: 14,
    color: BRAND_DERIVED.textMuted,
    minHeight: 20,
    textAlign: "center",
  },
};
