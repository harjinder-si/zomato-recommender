# Implementation Plan — AI-Powered Restaurant Recommendation System

Phase-wise plan for building the project defined in [problemStatement.md](./problemStatement.md) and [architecture.md](./architecture.md).

---

## Guiding Principles

- Ship vertical slices that are demoable after each phase
- Filter before calling the LLM; keep candidates small
- Dataset fields are the source of truth for name, cuisine, rating, and cost
- Prefer simple, testable modules over premature abstraction
- Defer out-of-scope items (accounts, live Zomato API, booking, maps)

---

## Phase Overview

| Phase | Name | Goal | Depends on |
|---|---|---|---|
| 0 | Project foundation | Repo, tooling, config skeleton | — |
| 1 | Data layer | Load, clean, filter restaurants | 0 |
| 2 | Preference → candidates | User input + non-LLM shortlist | 1 |
| 3 | LLM recommendation engine | Prompt, rank, explain, parse | 2 |
| 4 | Presentation & UX | Polished UI + empty/error/fallback | 3 |
| 5 | Hardening | Tests, logging, config, docs | 3–4 |

---

## Phase 0 — Project Foundation

**Goal:** Establish a runnable project skeleton aligned with the architecture layout.

### Tasks

1. Initialize the repository and package manager
2. Create the folder structure from architecture §6 (`src/`, `prompts/`, `config/`, `tests/`, `data/`, `Docs/`)
3. Add environment config pattern (`.env.example` for LLM keys; no secrets committed)
4. Add a minimal README with setup steps
5. Choose and pin core dependencies (dataset client, LLM SDK, UI/API framework)

### Deliverables

- Runnable empty app entrypoint
- `.env.example` and config placeholders (`MAX_CANDIDATES`, `DEFAULT_TOP_K`, budget thresholds, model name)
- Documented how to install and run

### Exit criteria

- [ ] Fresh clone + install instructions work
- [ ] Config loads without requiring a live LLM call
- [ ] Docs link to problem statement and architecture

---

## Phase 1 — Data Ingestion, Preprocess & Hard Filters

**Goal:** Reliable local access to a normalized restaurant catalog with preference-ready filters.

### Tasks

1. Load [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)
2. Cache the dataset locally after first download
3. Implement `Preprocessor`:
   - Handle nulls / bad types
   - Normalize location and cuisine strings
   - Coerce ratings to numeric
   - Map `cost_for_two` → `budget_band` (`low` / `medium` / `high`)
4. Define the canonical `Restaurant` model (`id`, `name`, `location`, `cuisines`, `cost_for_two`, `budget_band`, `rating`, optional text fields)
5. Implement `RestaurantRepository.findMatching(preferences)` with hard filters:
   - Location
   - Cuisine overlap
   - `rating >= min_rating`
   - Budget band
6. Add a small script/notebook to inspect distributions (locations, cuisines, cost percentiles) and tune budget thresholds

### Deliverables

- `DatasetLoader`, `Preprocessor`, `RestaurantRepository`
- Budget threshold config documented from real data
- Sample filtered query results (CLI or unit test fixtures)

### Exit criteria

- [ ] Dataset loads offline from cache on subsequent runs
- [ ] Filters return expected restaurants for known preference fixtures
- [ ] Empty filter results are handled cleanly (empty list, no crash)
- [ ] Budget mapping is configurable and documented

### Suggested tests

- Preprocess edge cases (missing rating/cost)
- Filter combinations (location + cuisine + rating + budget)
- Budget band boundary values

---

## Phase 2 — User Preferences & Candidate Listing (No LLM)

**Goal:** End-to-end path from user input to a deterministic shortlist.

### Tasks

1. Define `UserPreferences` model/validation:
   - `location`, `budget`, `cuisine`, `min_rating`
   - optional `additional_preferences`, `top_k`
2. Build preference input UI or API request schema
3. Wire `RecommendationService` (partial): validate → filter → return candidates
4. Display candidate list using dataset facts only (name, cuisine, rating, cost)
5. Cap list length with `DEFAULT_TOP_K` / `top_k` (heuristic order, e.g. rating descending)
6. UX for “no matches” with guidance to relax filters

### Deliverables

- Working preference form (or API) → candidate results
- Partial `RecommendationService` without LLM dependency
- Empty-state messaging

### Exit criteria

- [x] User can submit preferences and see matching restaurants
- [x] Invalid input is rejected with clear errors
- [x] Results show name, cuisine, rating, estimated cost
- [x] Demo works with LLM disabled

### Suggested tests

- Preference validation
- Service returns capped, sorted candidates
- Empty and over-constrained preference cases

---

## Phase 3 — Integration Layer & LLM Recommendation Engine

**Goal:** Rank filtered candidates with an LLM and produce preference-aligned explanations.

### Tasks

1. Implement `PromptBuilder`:
   - System instructions (grounding, ranking rules, JSON-only output)
   - User preferences block
   - Compact candidate payload (id, name, location, cuisines, rating, cost)
   - Soft preferences passed for ranking only
2. Version prompt templates under `prompts/`
3. Implement `LlmClient` (provider-agnostic wrapper; API key from env)
4. Enforce `MAX_CANDIDATES` before prompt construction
5. Implement `ResponseParser`:
   - Parse structured JSON
   - Drop hallucinated ids/names not in the candidate set
   - Optional one retry on malformed output
6. Implement `RecommendationAssembler`:
   - Join LLM rank/explanation with dataset facts
   - Return top-K recommendations + optional summary
7. Wire full `recommend()` pipeline in `RecommendationService`
8. Add heuristic fallback on LLM failure (rating-sorted candidates, no AI explanation or a static note)

### Deliverables

- Prompt templates + builder
- LLM client, parser, assembler
- Full recommendation response shape matching architecture output contract

### Exit criteria

- [x] Recommendations only reference filtered candidates
- [x] Each item includes AI explanation plus dataset name/cuisine/rating/cost
- [x] Malformed LLM output does not crash the app
- [x] LLM outage falls back predictably
- [x] Token usage stays bounded via candidate cap

### Suggested tests

- Prompt includes all preference fields and candidate ids
- Parser accepts valid JSON; rejects/skips unknown restaurants
- Assembler preserves dataset facts over LLM-copied fields
- Fallback path when LLM client throws

**Provider note:** Phase 3 uses **Groq** (`LLM_PROVIDER=groq`, default model `openai/gpt-oss-20b`). Set `LLM_API_KEY` or `GROQ_API_KEY`.

---

## Phase 4 — Presentation Polish & Resilience UX

**Goal:** User-friendly display of recommendations with clear loading, empty, and error states.

### Tasks

1. Recommendation cards/list:
   - Restaurant name, cuisine, rating, estimated cost
   - AI-generated explanation
   - Optional overall summary
2. Loading state while LLM runs
3. Empty state (no candidates) vs error state (LLM/config failure) vs fallback state
4. Basic responsive layout for desktop and mobile
5. Lightweight copy/UX polish (labels, budget wording, rating format)
6. Optional: show “ranked by AI” vs “sorted by rating (fallback)” badge

### Deliverables

- Polished UI (or CLI formatting) for the full happy path
- Distinct empty / error / fallback presentations

### Exit criteria

- [x] Happy-path demo is clear and readable
- [x] User understands when results are AI-ranked vs fallback
- [x] Long explanations wrap without breaking layout
- [x] Works on narrow viewports if web UI

---

## Phase 5 — Hardening, Observability & Docs

**Goal:** Make the system maintainable, testable, and operable.

### Tasks

1. Expand automated tests for filter, prompt contract, parser, and service orchestration
2. Add structured logging: preference summary/hash, candidate count, LLM latency, parse success/failure
3. Finalize config surface (model, thresholds, caps, prompt version)
4. Document setup, env vars, budget mapping, and how to run without LLM (Phase 2 mode)
5. Smoke-test script for a few fixed preference scenarios
6. Review architecture doc for any implementation deltas; update if needed

### Deliverables

- Test suite covering critical paths
- Logging + config finalized
- Updated README / runbook

### Exit criteria

- [ ] Core unit/integration tests pass
- [ ] New contributor can run the app from README alone
- [ ] Failure modes are observable in logs
- [ ] Docs (`problemStatement`, `architecture`, this plan) remain consistent

---

## Cross-Phase Checklist (Do Continuously)

- Keep modules aligned with architecture layers (data / integration / ai / services / app)
- Never commit API keys or raw `.env` files
- Prefer JSON contracts between LLM and app
- Revisit budget thresholds if dataset statistics change
- Avoid sending the full dataset to the LLM

---

## Milestone Demo Script

Use this after Phase 4 (or earlier subsets):

1. **Phase 1 demo:** Show filtered candidates for “Bangalore + Italian + medium + rating ≥ 4.0”
2. **Phase 2 demo:** Same via UI/API without LLM
3. **Phase 3 demo:** Same prefs + “family-friendly” → ranked list with explanations
4. **Failure demo:** Disconnect LLM / invalid key → fallback list still useful
5. **Empty demo:** Impossible filters → clear relax-filters message

---

## Estimated Effort (Indicative)

| Phase | Relative effort |
|---|---|
| 0 Foundation | S |
| 1 Data layer | M |
| 2 Preferences + candidates | M |
| 3 LLM engine | L |
| 4 UI polish | M |
| 5 Hardening | M |

S ≈ small, M ≈ medium, L ≈ largest relative slice. Adjust based on stack familiarity and UI ambition.

---

## Definition of Done (Project)

The project is complete when:

1. User preferences drive filtering and LLM ranking
2. Recommendations are grounded in the Hugging Face Zomato dataset
3. Each result shows name, cuisine, rating, cost, and an AI explanation
4. Empty, error, and fallback paths are handled
5. Setup and architecture are documented; critical paths are tested

---

## Next Action

Start **Phase 0**: scaffold the repo structure, config, and README, then proceed to Phase 1 data loading.
