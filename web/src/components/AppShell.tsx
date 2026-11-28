import type { ReactNode } from "react";

import type { LlmStatus } from "../api/types";

interface AppShellProps {
  llmStatus: LlmStatus;
  children: ReactNode;
}

export function AppShell({ llmStatus, children }: AppShellProps) {
  const chipClass =
    llmStatus.kind === "on"
      ? "status-chip on"
      : llmStatus.kind === "off"
        ? "status-chip off"
        : "status-chip off";

  return (
    <>
      <div className="atmosphere" aria-hidden="true">
        <div className="glow glow-brand" />
        <div className="glow glow-ai" />
      </div>

      <header className="topbar">
        <div className="topbar-inner">
          <a className="brand" href="/">
            <span className="brand-word">zomato</span>
            <span className="brand-badge">
              <span className="brand-dot" aria-hidden="true" />
              Recommender
            </span>
          </a>

          <div className={chipClass} aria-live="polite">
            <span className="status-ping" aria-hidden="true" />
            <span>{llmStatus.label}</span>
          </div>
        </div>
      </header>

      <main>{children}</main>

      <footer className="footer">
        <p>Dataset-backed recommendations · Groq ranking when enabled</p>
      </footer>
    </>
  );
}
