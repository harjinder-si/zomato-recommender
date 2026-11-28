# Architecture — AI-Powered Restaurant Recommendation System

## 1. Purpose

This document defines the system architecture for an AI-powered restaurant recommendation service inspired by Zomato. The system combines structured restaurant data with an LLM to produce ranked, explained recommendations from user preferences.

Related context: [problemStatement.md](./problemStatement.md)

---

## 2. Architectural Goals

| Goal | Description |
|---|---|
| Preference-driven | Recommendations must respect location, budget, cuisine, rating, and free-text preferences |
| Grounded answers | LLM output must be based on filtered dataset candidates, not invented restaurants |
| Clear UX | Users see name, cuisine, rating, cost, and a short AI explanation |
| Modular design | Data, filtering, prompting, LLM, and UI remain independently replaceable |
| Cost-aware LLM use | Filter first; send only a small candidate set to the LLM |

---

## 3. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              Presentation                                │
│   Web UI / CLI — preference form + ranked recommendation cards          │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ UserPreferences
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              Application                                 │
│   Recommendation Service — orchestrates filter → prompt → LLM → parse   │
└───────┬───────────────────────────────┬─────────────────────────────────┘
        │                               │
        ▼                               ▼
┌───────────────────┐         ┌───────────────────┐
│  Data Layer       │         │  AI Layer         │
│  Dataset loader   │         │  Prompt builder   │
│  Preprocessor     │         │  LLM client       │
│  Restaurant store │         │  Response parser  │
└─────────┬─────────┘         └─────────┬─────────┘
          │                             │
          ▼                             ▼
┌───────────────────┐         ┌───────────────────┐
│  Hugging Face     │         │  LLM Provider     │
│  Zomato dataset   │         │  (API / local)    │
└───────────────────┘         └───────────────────┘
```

### Request flow (happy path)

1. User submits preferences.
2. Application validates input.
3. Data layer returns restaurants matching hard filters (location, budget band, cuisine, min rating).
4. Integration layer builds a structured prompt from the top-N candidates + soft preferences.
5. LLM ranks candidates and writes short explanations.
6. Application parses/validates the LLM response against candidate IDs/names.
7. Presentation renders the top recommendations.

---

## 4. Component Design

### 4.1 Presentation Layer

**Responsibility:** Collect preferences and display results.

**Inputs collected:**

| Field | Type | Notes |
|---|---|---|
| `location` | string | e.g. Bangalore |
| `budget` | enum | `low` \| `medium` \| `high` |
| `cuisine` | string | e.g. Italian, Chinese |
| `min_rating` | number | e.g. 4.0 |
| `additional_preferences` | string (optional) | e.g. family-friendly, quick service |
| `top_k` | number (optional) | number of results to show (default 5) |

**Outputs displayed per recommendation:**

- Restaurant name
- Cuisine
- Rating
- Estimated cost
- AI-generated explanation
- Optional overall summary from the LLM

---

### 4.2 Application / Orchestration Layer

**Responsibility:** Single entry point that coordinates the pipeline.

**Core service:** `RecommendationService`

```
recommend(preferences) -> RecommendationResult
  1. validate(preferences)
  2. candidates = restaurantRepository.findMatching(preferences)
  3. if candidates empty → return empty / helpful message
  4. prompt = promptBuilder.build(preferences, candidates[:MAX_CANDIDATES])
  5. raw = llmClient.generate(prompt)
  6. ranked = responseParser.parse(raw, candidates)
  7. return { recommendations: ranked[:top_k], summary? }
```

**Guards:**

- Cap candidates sent to the LLM (e.g. 15–30) to control token cost and latency
- Prefer deterministic hard filters before LLM ranking
- Reject LLM suggestions that are not in the candidate set

---

### 4.3 Data Layer

**Responsibility:** Ingest, preprocess, and query restaurant records.

#### Dataset source

- [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)

#### Canonical restaurant model

Normalized internal schema used across filtering and prompting:

| Field | Description |
|---|---|
| `id` | Stable identifier (dataset index or generated key) |
| `name` | Restaurant name |
| `location` | City / area |
| `cuisines` | List of cuisine tags |
| `cost_for_two` | Numeric cost (or mapped budget band) |
| `budget_band` | Derived: `low` / `medium` / `high` |
| `rating` | Aggregate rating |
| `votes` / `reviews` | Optional text used for soft preference matching |
| `raw` | Optional original row for debugging |

#### Subcomponents

| Component | Role |
|---|---|
| `DatasetLoader` | Fetch/load Hugging Face dataset (local cache preferred after first load) |
| `Preprocessor` | Clean nulls, normalize cuisine strings, map cost → budget band, coerce ratings |
| `RestaurantRepository` | In-memory or lightweight index for filter queries |

#### Filtering strategy (hard constraints)

Applied before LLM:

1. Location match (exact / contains / normalized city)
2. Cuisine overlap with requested cuisine
3. Rating ≥ `min_rating`
4. Budget band match via `cost_for_two` thresholds

Soft preferences (family-friendly, ambience, etc.) are **not** hard-filtered; they are expressed in the LLM prompt for ranking/explanation.

#### Budget mapping (example thresholds — tune from dataset distribution)

| Budget | Example rule |
|---|---|
| `low` | `cost_for_two` ≤ P33 |
| `medium` | P33 < `cost_for_two` ≤ P66 |
| `high` | `cost_for_two` > P66 |

Use dataset percentiles or fixed domain thresholds; document the chosen mapping in code/config.

---

### 4.4 Integration Layer (Filter + Prompt)

**Responsibility:** Bridge structured data and the LLM.

#### Prompt Builder

Constructs a prompt with:

1. **System / role instructions** — recommend only from provided candidates; rank by fit; explain briefly; return structured output
2. **User preferences block** — location, budget, cuisine, min rating, additional preferences
3. **Candidate restaurants block** — compact JSON/CSV of filtered restaurants
4. **Output contract** — ranked list with restaurant `id`/`name`, score/rank, explanation, optional summary

#### Prompt design principles

- Grounding: “Only recommend restaurants from the candidate list”
- Ranking criteria: preference match first, then rating/cost as tie-breakers
- Explanations: short (1–2 sentences), preference-specific
- Structured output: JSON preferred for reliable parsing

#### Example output contract (LLM → app)

```json
{
  "summary": "Short overview of the shortlist.",
  "recommendations": [
    {
      "id": "42",
      "name": "Example Bistro",
      "rank": 1,
      "explanation": "Fits your Italian + medium budget prefs with a strong rating."
    }
  ]
}
```

---

### 4.5 Recommendation Engine (AI Layer)

**Responsibility:** Rank candidates and generate human-like explanations.

| Component | Role |
|---|---|
| `LlmClient` | Calls the configured LLM provider with temperature/token limits |
| `ResponseParser` | Parses JSON (with fallback/repair), maps to candidate records |
| `RecommendationAssembler` | Merges LLM ranks with dataset fields (cuisine, rating, cost) |

**Important:** The LLM ranks and explains; **authoritative facts** (name, cuisine, rating, cost) come from the dataset record, not from free-form LLM text.

#### Failure modes

| Case | Behavior |
|---|---|
| No candidates after filter | Return empty result + message to relax filters |
| LLM timeout / error | Optionally fall back to heuristic ranking (rating desc) without AI explanations, or surface error |
| Malformed LLM JSON | Retry once with stricter instruction, else heuristic fallback |
| Hallucinated restaurant | Drop entries not in candidate set |

---

## 5. End-to-End Data Flow

```
┌────────────┐   preferences    ┌────────────────────┐
│    User    │ ───────────────► │ Recommendation API │
└────────────┘                  └─────────┬──────────┘
                                          │
                              validate + normalize
                                          │
                                          ▼
                               ┌────────────────────┐
                               │ RestaurantRepository│
                               │ hard filters        │
                               └─────────┬──────────┘
                                          │ candidates[]
                                          ▼
                               ┌────────────────────┐
                               │ PromptBuilder       │
                               └─────────┬──────────┘
                                          │ prompt
                                          ▼
                               ┌────────────────────┐
                               │ LLM Provider        │
                               └─────────┬──────────┘
                                          │ ranked JSON
                                          ▼
                               ┌────────────────────┐
                               │ Parser + Assembler  │
                               │ (join dataset facts)│
                               └─────────┬──────────┘
                                          │
                                          ▼
                               Top-K recommendations UI
```

---

## 6. Suggested Project Structure

Technology-agnostic layout (adapt to Python/Node as chosen):

```
Zomato/
├── Docs/
│   ├── problemStatement.md
│   └── architecture.md
├── data/                      # optional local cache of dataset
├── src/
│   ├── app/                   # API or UI entrypoints
│   ├── domain/                # Restaurant, UserPreferences, Recommendation models
│   ├── data/
│   │   ├── loader.py|ts
│   │   ├── preprocessor.py|ts
│   │   └── repository.py|ts
│   ├── integration/
│   │   └── prompt_builder.py|ts
│   ├── ai/
│   │   ├── llm_client.py|ts
│   │   └── response_parser.py|ts
│   └── services/
│       └── recommendation_service.py|ts
├── prompts/                   # versioned prompt templates
├── config/                    # budget thresholds, model name, top-N
├── tests/
└── README.md
```

---

## 7. Configuration Surface

| Config | Purpose |
|---|---|
| Dataset path / HF dataset id | Source of restaurant data |
| Budget thresholds | Map cost → low/medium/high |
| `MAX_CANDIDATES` | Max restaurants in LLM prompt |
| `DEFAULT_TOP_K` | Results shown to user |
| LLM model + API key | Provider settings |
| Temperature / max tokens | Generation controls |
| Prompt template version | Reproducible prompt iterations |

Secrets (API keys) must live in environment variables or a secrets manager — never in source control.

---

## 8. Non-Functional Considerations

| Concern | Approach |
|---|---|
| Latency | Cache dataset in memory; keep candidate set small; stream UI if supported |
| Cost | Hard-filter before LLM; structured short prompts |
| Reliability | Parse validation + heuristic fallback |
| Observability | Log preference hash, candidate count, LLM latency, parse success |
| Privacy | Do not log full prompts with PII if preferences become identifiable later |
| Extensibility | Swap LLM provider or UI without changing domain models |

---

## 9. Sequence Diagram (Recommend)

```
User          UI/API         RecommendationService      Repository       PromptBuilder      LLM
 │               │                     │                     │                 │              │
 │ submit prefs  │                     │                     │                 │              │
 │──────────────►│ recommend(prefs)    │                     │                 │              │
 │               │────────────────────►│ findMatching(prefs) │                 │              │
 │               │                     │────────────────────►│                 │              │
 │               │                     │◄── candidates ──────│                 │              │
 │               │                     │ build(prefs, cands) │                 │              │
 │               │                     │─────────────────────────────────────►│              │
 │               │                     │◄──────── prompt ────────────────────│              │
 │               │                     │ generate(prompt)                    │              │
 │               │                     │─────────────────────────────────────────────────────►│
 │               │                     │◄──────── ranked JSON ───────────────────────────────│
 │               │                     │ parse + assemble                    │              │
 │               │◄── RecommendationResult                   │                 │              │
 │◄── render ────│                     │                     │                 │              │
```

---

## 10. Design Decisions

1. **Filter-then-LLM, not LLM-over-full-dataset** — keeps answers grounded and costs predictable.
2. **Dataset facts are source of truth** — LLM provides ranking narrative; UI fields come from records.
3. **Soft preferences only in the prompt** — avoids brittle keyword filters for vague asks like “family-friendly.”
4. **Structured LLM output** — enables reliable assembly and hallucination checks.
5. **Modular layers** — data, integration, AI, and presentation can evolve independently.

---

## 11. Out of Scope (Initial Version)

Unless later required:

- User accounts / personalization history
- Live Zomato API integration
- Maps / geolocation routing
- Booking / payments
- Multi-city realtime inventory

---

## 12. Implementation Phases

| Phase | Deliverable |
|---|---|
| 1 | Dataset load + preprocess + hard filters |
| 2 | Preference input + candidate listing (no LLM) |
| 3 | Prompt builder + LLM ranking/explanations |
| 4 | UI polish + empty/error/fallback states |
| 5 | Config, logging, tests around filter + parse |

This architecture is the reference for implementation; deviations should update this document.
