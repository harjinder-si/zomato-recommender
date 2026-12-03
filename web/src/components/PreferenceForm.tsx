import type { FormEvent, ReactNode } from "react";

import type { BudgetBand, UserPreferences } from "../api/types";

/** Most results one search may request; the UI shows them 10 per page. */
export const MAX_RESULTS = 100;

export interface PreferenceFormState {
  location: string;
  cuisine: string;
  budget: BudgetBand;
  min_rating: string;
  top_k: string;
  additional_preferences: string;
}

interface PreferenceFormProps {
  values: PreferenceFormState;
  locations: string[];
  locationsLoading: boolean;
  locationsError: boolean;
  submitting: boolean;
  onChange: (patch: Partial<PreferenceFormState>) => void;
  onSubmit: (preferences: UserPreferences) => void;
}

export function PreferenceForm({
  values,
  locations,
  locationsLoading,
  locationsError,
  submitting,
  onChange,
  onSubmit,
}: PreferenceFormProps) {
  const locationDisabled = locationsLoading || locationsError || !locations.length;

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const payload: UserPreferences = {
      location: values.location.trim(),
      budget: values.budget,
      min_rating: Number(values.min_rating),
    };

    const cuisine = values.cuisine.trim();
    if (cuisine) payload.cuisine = cuisine;

    const topK = Math.round(Number(values.top_k.trim()));
    if (values.top_k.trim() && Number.isFinite(topK)) {
      payload.top_k = Math.min(MAX_RESULTS, Math.max(1, topK));
    }

    const extra = values.additional_preferences.trim();
    if (extra) payload.additional_preferences = extra;

    onSubmit(payload);
  }

  let locationOptions: ReactNode;
  if (locationsLoading) {
    locationOptions = <option value="">Loading locations…</option>;
  } else if (locationsError) {
    locationOptions = <option value="">Could not load locations</option>;
  } else if (!locations.length) {
    locationOptions = <option value="">No locations available</option>;
  } else {
    locationOptions = (
      <>
        <option value="" disabled>
          Select a location
        </option>
        {locations.map((name) => (
          <option key={name} value={name}>
            {name}
          </option>
        ))}
      </>
    );
  }

  return (
    <section className="prefs-shell" aria-labelledby="prefs-title">
      <div className="prefs-head">
        <div className="prefs-title-row">
          <span className="material-symbols-outlined prefs-icon" aria-hidden="true">
            filter_alt
          </span>
          <h2 id="prefs-title">Discovery constraints</h2>
        </div>
        <span className="phase-chip">Filter phase</span>
      </div>

      <form className="prefs" onSubmit={handleSubmit} noValidate>
        <div className="field-grid">
          <label className="field">
            <span className="field-label">
              <span className="material-symbols-outlined" aria-hidden="true">
                pin_drop
              </span>
              Location
            </span>
            <div className="control">
              <select
                name="location"
                required
                disabled={locationDisabled}
                value={values.location}
                onChange={(e) => onChange({ location: e.target.value })}
              >
                {locationOptions}
              </select>
              <span
                className="material-symbols-outlined control-icon"
                aria-hidden="true"
              >
                expand_more
              </span>
            </div>
          </label>

          <label className="field">
            <span className="field-label">
              <span className="material-symbols-outlined" aria-hidden="true">
                restaurant_menu
              </span>
              Cuisine <em>(optional)</em>
            </span>
            <div className="control">
              <input
                name="cuisine"
                placeholder="e.g. Italian — leave blank for any"
                value={values.cuisine}
                onChange={(e) => onChange({ cuisine: e.target.value })}
              />
            </div>
          </label>

          <label className="field">
            <span className="field-label">
              <span className="material-symbols-outlined" aria-hidden="true">
                payments
              </span>
              Budget
            </span>
            <div className="control">
              <select
                name="budget"
                value={values.budget}
                onChange={(e) =>
                  onChange({ budget: e.target.value as BudgetBand })
                }
              >
                <option value="low">Low — lighter spend</option>
                <option value="medium">Medium — balanced</option>
                <option value="high">High — splurge-friendly</option>
              </select>
              <span
                className="material-symbols-outlined control-icon"
                aria-hidden="true"
              >
                expand_more
              </span>
            </div>
          </label>

          <label className="field">
            <span className="field-label">
              <span className="material-symbols-outlined" aria-hidden="true">
                star
              </span>
              Minimum rating
            </span>
            <div className="control">
              <input
                name="min_rating"
                type="number"
                min={0}
                max={5}
                step={0.1}
                required
                value={values.min_rating}
                onChange={(e) => onChange({ min_rating: e.target.value })}
              />
            </div>
          </label>

          <label className="field">
            <span className="field-label">
              <span className="material-symbols-outlined" aria-hidden="true">
                format_list_numbered
              </span>
              How many results <em>(optional)</em>
            </span>
            <div className="control">
              <input
                name="top_k"
                type="number"
                min={1}
                max={MAX_RESULTS}
                step={1}
                inputMode="numeric"
                placeholder={`1–${MAX_RESULTS} · shown 10 per page`}
                value={values.top_k}
                onChange={(e) => onChange({ top_k: e.target.value })}
                onBlur={() => {
                  const raw = values.top_k.trim();
                  if (!raw) return;
                  const n = Math.round(Number(raw));
                  onChange({
                    top_k: Number.isFinite(n)
                      ? String(Math.min(MAX_RESULTS, Math.max(1, n)))
                      : "",
                  });
                }}
              />
            </div>
          </label>

          <label className="field wide">
            <span className="field-label">
              <span className="material-symbols-outlined" aria-hidden="true">
                psychology
              </span>
              Anything else? <em>(optional)</em>
            </span>
            <div className="control">
              <input
                name="additional_preferences"
                placeholder="e.g. family-friendly, quiet, outdoor seating"
                value={values.additional_preferences}
                onChange={(e) =>
                  onChange({ additional_preferences: e.target.value })
                }
              />
              <span
                className="material-symbols-outlined control-icon accent"
                aria-hidden="true"
              >
                temp_preferences_custom
              </span>
            </div>
          </label>
        </div>

        <div className="actions">
          <p className="hint">
            <span className="material-symbols-outlined" aria-hidden="true">
              bolt
            </span>
            <span>
              <strong>Hard filters prune first.</strong> AI only ranks within
              matching restaurants.
            </span>
          </p>
          <button type="submit" id="submit-btn" disabled={submitting}>
            <span className="material-symbols-outlined" aria-hidden="true">
              auto_awesome
            </span>
            Get recommendations
          </button>
        </div>
      </form>
    </section>
  );
}
