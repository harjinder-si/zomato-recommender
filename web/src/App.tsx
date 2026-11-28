import { useEffect, useState } from "react";

import { ApiError, fetchHealth, fetchMeta, recommend } from "./api/client";
import type { LlmStatus, UserPreferences } from "./api/types";
import { AppShell } from "./components/AppShell";
import { Hero } from "./components/Hero";
import {
  PreferenceForm,
  type PreferenceFormState,
} from "./components/PreferenceForm";
import { ResultsPanel, type ResultsView } from "./components/ResultsPanel";

const INITIAL_FORM: PreferenceFormState = {
  location: "",
  cuisine: "",
  budget: "medium",
  min_rating: "4.0",
  top_k: "",
  additional_preferences: "",
};

export default function App() {
  const [form, setForm] = useState<PreferenceFormState>(INITIAL_FORM);
  const [locations, setLocations] = useState<string[]>([]);
  const [locationsLoading, setLocationsLoading] = useState(true);
  const [locationsError, setLocationsError] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [llmStatus, setLlmStatus] = useState<LlmStatus>({
    kind: "loading",
    label: "Checking AI…",
  });
  const [results, setResults] = useState<ResultsView>({ kind: "idle" });

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const health = await fetchHealth();
        if (cancelled) return;
        if (health.llm_enabled && health.llm_api_key_set) {
          setLlmStatus({
            kind: "on",
            label: `AI Active · ${health.llm_model || health.llm_provider || "groq"}`,
          });
        } else if (health.llm_enabled) {
          setLlmStatus({ kind: "off", label: "AI key missing · fallback" });
        } else {
          setLlmStatus({ kind: "off", label: "AI off · rating sort" });
        }
      } catch {
        if (!cancelled) {
          setLlmStatus({ kind: "off", label: "Status unavailable" });
        }
      }

      try {
        const meta = await fetchMeta();
        if (cancelled) return;
        const locs = Array.isArray(meta.locations) ? meta.locations : [];
        setLocations(locs);
        setLocationsError(false);
        const preferred =
          locs.find((name) => name.toLowerCase() === "banashankari") ||
          locs[0] ||
          "";
        setForm((prev) => ({ ...prev, location: preferred }));
      } catch {
        if (!cancelled) {
          setLocations([]);
          setLocationsError(true);
        }
      } finally {
        if (!cancelled) setLocationsLoading(false);
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleSubmit(preferences: UserPreferences) {
    setSubmitting(true);
    setResults({ kind: "loading" });

    try {
      const body = await recommend(preferences);
      if (
        body.mode === "empty" ||
        !body.recommendations ||
        body.recommendations.length === 0
      ) {
        setResults({
          kind: "empty",
          message:
            body.message ||
            "No restaurants matched your filters. Try relaxing location, cuisine, budget, or rating.",
        });
        return;
      }
      setResults({ kind: "success", data: body });
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : "Could not reach the API. Is the server running?";
      setResults({ kind: "error", message });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell llmStatus={llmStatus}>
      <Hero />
      <PreferenceForm
        values={form}
        locations={locations}
        locationsLoading={locationsLoading}
        locationsError={locationsError}
        submitting={submitting}
        onChange={(patch) => setForm((prev) => ({ ...prev, ...patch }))}
        onSubmit={handleSubmit}
      />
      <ResultsPanel view={results} />
    </AppShell>
  );
}
