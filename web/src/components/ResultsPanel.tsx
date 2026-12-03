import { useEffect, useRef, useState } from "react";

import type { RecommendationResult } from "../api/types";
import { EmptyState } from "./EmptyState";
import { ErrorState } from "./ErrorState";
import { LoadingSkeleton } from "./LoadingSkeleton";
import { Pagination } from "./Pagination";
import { RestaurantCard } from "./RestaurantCard";

export const PAGE_SIZE = 10;

export type ResultsView =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "empty"; message: string }
  | { kind: "success"; data: RecommendationResult };

interface ResultsPanelProps {
  view: ResultsView;
}

export function ResultsPanel({ view }: ResultsPanelProps) {
  const panelRef = useRef<HTMLElement>(null);
  // Page is tied to the result set it was chosen for, so a new search
  // (new data object) naturally starts on page 1.
  const resultKey = view.kind === "success" ? view.data : null;
  const [pageState, setPageState] = useState<{
    key: RecommendationResult | null;
    page: number;
  }>({ key: null, page: 1 });
  const page = pageState.key === resultKey ? pageState.page : 1;

  useEffect(() => {
    if (
      view.kind === "success" ||
      view.kind === "empty" ||
      view.kind === "error"
    ) {
      panelRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [view]);

  if (view.kind === "idle") return null;

  const items = view.kind === "success" ? view.data.recommendations : [];
  const pageCount = Math.max(1, Math.ceil(items.length / PAGE_SIZE));
  const currentPage = Math.min(page, pageCount);
  const firstIndex = (currentPage - 1) * PAGE_SIZE;
  const pageItems = items.slice(firstIndex, firstIndex + PAGE_SIZE);

  function goToPage(next: number) {
    setPageState({
      key: resultKey,
      page: Math.min(Math.max(1, next), pageCount),
    });
    panelRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  const title =
    view.kind === "empty"
      ? "No matches"
      : view.kind === "success"
        ? `Top recommendations for ${
            view.data.preferences.location || "your area"
          }`
        : "Recommendations";

  const successMode =
    view.kind === "success" &&
    (view.data.mode === "ai" || view.data.mode === "fallback")
      ? view.data.mode
      : null;

  return (
    <section ref={panelRef} className="results-panel">
      <div className="results-head">
        <div>
          <h2>{title}</h2>
          {view.kind === "loading" ? (
            <p className="results-meta">Working…</p>
          ) : null}
          {view.kind === "success" ? (
            <p className="results-meta">
              Found <strong>{view.data.total_matches} strict matches</strong>
              {" · "}Showing {firstIndex + 1}–{firstIndex + pageItems.length} of{" "}
              {view.data.returned}
            </p>
          ) : null}
        </div>

        {successMode === "ai" ? (
          <p className="mode-badge ai">
            <span className="material-symbols-outlined" aria-hidden="true">
              auto_awesome
            </span>
            <span>Ranked by AI</span>
          </p>
        ) : null}

        {successMode === "fallback" ? (
          <p className="mode-badge fallback">
            <span className="material-symbols-outlined" aria-hidden="true">
              sort
            </span>
            <span>Sorted by rating</span>
          </p>
        ) : null}
      </div>

      {view.kind === "loading" ? <LoadingSkeleton /> : null}
      {view.kind === "empty" ? <EmptyState message={view.message} /> : null}
      {view.kind === "error" ? <ErrorState message={view.message} /> : null}

      {view.kind === "success" &&
      successMode === "fallback" &&
      view.data.message ? (
        <div className="fallback-note">
          <span className="material-symbols-outlined" aria-hidden="true">
            info
          </span>
          <p>{view.data.message}</p>
        </div>
      ) : null}

      {view.kind === "success" && view.data.summary ? (
        <div className="summary">
          <div className="summary-icon" aria-hidden="true">
            <span className="material-symbols-outlined">insights</span>
          </div>
          <div>
            <span className="summary-label">Reranker synthesis</span>
            <p>{view.data.summary}</p>
          </div>
        </div>
      ) : null}

      {view.kind === "success" && successMode ? (
        <>
          <div className="results">
            {pageItems.map((item) => (
              <RestaurantCard key={item.id} item={item} mode={successMode} />
            ))}
          </div>
          <Pagination
            page={currentPage}
            pageCount={pageCount}
            onPageChange={goToPage}
          />
        </>
      ) : null}
    </section>
  );
}
