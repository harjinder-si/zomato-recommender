# Edge Cases & Corner Scenarios

Catalog of edge cases and corner scenarios for the AI-powered restaurant recommendation system.

Related: [architecture.md](./architecture.md) · [implementation-plan.md](./implementation-plan.md) · [problemStatement.md](./problemStatement.md)

**Legend — severity**

| Level | Meaning |
|---|---|
| P0 | Must handle; crash/wrong recommendations if ignored |
| P1 | Should handle; poor UX or unreliable results |
| P2 | Nice to harden; rare or cosmetic |

**Expected behavior** columns align with architecture failure modes (empty result, heuristic fallback, drop hallucinated entries, clear validation errors).

---

## 1. Data Ingestion & Preprocessing

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| D01 | Hugging Face download fails (network / 403 / rate limit) | Clear error; do not hang; allow retry or use cache if present | P0 | 1 |
| D02 | Local cache missing on offline run | Fail with actionable message (run once online / set cache path) | P0 | 1 |
| D03 | Cache corrupted or partial | Detect load failure; rebuild cache or error clearly | P1 | 1 |
| D04 | Dataset schema differs from expected columns | Fail fast at startup with missing-field report | P0 | 1 |
| D05 | Row has `null` / empty restaurant name | Skip row or mark invalid; never show blank name in UI | P0 | 1 |
| D06 | Missing or non-numeric rating (`"NEW"`, `"-"`, `""`, `null`) | Coerce to `null`/exclude from rating filters; do not crash | P0 | 1 |
| D07 | Missing or non-numeric `cost_for_two` | Exclude from budget-band match or assign unknown band; document rule | P0 | 1 |
| D08 | Rating out of expected range (e.g. >5, negative) | Clamp, drop, or keep with documented rule; filters stay consistent | P1 | 1 |
| D09 | Cost is zero or extremely high outlier | Still map to a band; thresholds should not break on outliers | P1 | 1 |
| D10 | Cuisine field is multi-value string (`"Italian, Chinese"`) vs list | Normalize to list of trimmed tags before overlap checks | P0 | 1 |
| D11 | Cuisine/location casing and whitespace (`" italian "`, `"BANGALORE"`) | Case-insensitive, trimmed matching | P0 | 1 |
| D12 | Duplicate restaurant rows (same name/location) | Stable `id`s; avoid duplicate cards in one response when possible | P1 | 1 |
| D13 | Special characters / unicode in names (`café`, `&`, quotes) | Preserve in storage/UI; escape safely in prompts/JSON | P1 | 1 |
| D14 | Extremely long review/votes text | Truncate before prompt inclusion; keep full data optional for debug | P1 | 1, 3 |
| D15 | Empty dataset after preprocess (all rows invalid) | Startup or query returns empty with “dataset unavailable” messaging | P0 | 1 |
| D16 | Budget percentile thresholds equal (tiny/skewed sample) | Guard against zero-width bands; fall back to fixed thresholds | P1 | 1 |

---

## 2. User Preference Input & Validation

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| U01 | Missing required field (location / budget / cuisine / min_rating) | Validation error; do not call repository or LLM | P0 | 2 |
| U02 | Empty strings or whitespace-only inputs | Treat as missing; reject with field-level errors | P0 | 2 |
| U03 | Invalid budget (`"cheap"`, `"500"`, typo) | Reject; only `low` \| `medium` \| `high` | P0 | 2 |
| U04 | `min_rating` non-numeric or NaN | Reject with clear message | P0 | 2 |
| U05 | `min_rating` out of range (e.g. `-1`, `6`, `999`) | Reject or clamp per documented policy | P1 | 2 |
| U06 | `top_k` ≤ 0 | Reject or default to `DEFAULT_TOP_K` | P1 | 2 |
| U07 | `top_k` very large (e.g. 10_000) | Cap to max allowed (≤ `MAX_CANDIDATES` or UI max) | P0 | 2, 3 |
| U08 | Unknown / misspelled location (`"Bangalor"`) | Zero matches + relax-filters guidance (optional fuzzy later) | P1 | 2 |
| U09 | Unknown / rare cuisine with no dataset overlap | Empty candidates; helpful message | P1 | 2 |
| U10 | Location uses alternate spelling (`"Bengaluru"` vs `"Bangalore"`) | Document matching rule; normalize aliases if supported | P1 | 1, 2 |
| U11 | Cuisine synonym (`"Chinese"` vs `"North Chinese"`, `"Pizza"` vs `"Italian"`) | Overlap on tags only unless synonyms configured | P2 | 2 |
| U12 | `additional_preferences` empty / omitted | Valid; prompt omits soft-pref block or sends none | P1 | 2, 3 |
| U13 | `additional_preferences` extremely long | Truncate for prompt; validate max length in UI/API | P1 | 2, 3 |
| U14 | Conflicting soft prefs (`"quiet"` + `"lively nightlife"`) | Still call LLM; explanations may note tradeoffs | P2 | 3 |
| U15 | Soft prefs contradict hard filters (`budget=low` + `"fine dining luxury"`) | Hard filters win; LLM ranks within remaining set | P1 | 3 |
| U16 | Injection-like text in free-form prefs (prompt injection attempts) | Treat as data; system prompt enforces grounding + JSON-only | P0 | 3 |
| U17 | Concurrent / double form submit | Disable submit or debounce; single in-flight request | P1 | 4 |

---

## 3. Filtering & Candidate Selection

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| F01 | No restaurants match all hard filters | Empty result; message to relax location/cuisine/budget/rating | P0 | 2 |
| F02 | Over-constrained combo (high rating + low budget + rare cuisine) | Empty or very small set; same empty UX | P0 | 2 |
| F03 | Exactly one matching restaurant | Return single recommendation; skip “top-K” padding | P1 | 2, 3 |
| F04 | Matches equal `DEFAULT_TOP_K` | Return all; no LLM underfill issues | P2 | 2 |
| F05 | Matches >> `MAX_CANDIDATES` | Pre-rank heuristically (e.g. rating desc), send only top `MAX_CANDIDATES` to LLM | P0 | 3 |
| F06 | Budget band boundary value (cost exactly at P33 / P66) | Inclusive rules as documented; unit-test boundaries | P0 | 1 |
| F07 | Restaurant with multiple cuisines matches if any tag overlaps | Include on partial cuisine overlap | P0 | 1 |
| F08 | Location substring ambiguity (`"North"` matching many areas) | Prefer normalized city/area field; document match mode | P1 | 1 |
| F09 | Rating filter with restaurants that have null rating | Exclude nulls from `rating >= min` unless policy says otherwise | P0 | 1 |
| F10 | All matches have identical ratings | Stable secondary sort (name/id) for deterministic lists | P1 | 2 |
| F11 | Soft preference cannot be verified from candidate fields | Still include candidates; LLM may give weaker explanations | P2 | 3 |

---

## 4. Prompt Construction

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| P01 | Candidate list empty when builder is called | Builder not invoked; service short-circuits to empty result | P0 | 3 |
| P02 | Candidate payload would exceed token budget | Enforce `MAX_CANDIDATES` + field truncation | P0 | 3 |
| P03 | Restaurant fields contain quotes/newlines that break JSON in prompt | Serialize via proper JSON encoding | P0 | 3 |
| P04 | Missing optional soft preferences | Prompt remains valid without that section | P1 | 3 |
| P05 | Prompt template file missing / wrong version | Fail with config error before LLM call | P0 | 3, 5 |
| P06 | Duplicate candidate ids in prompt | Deduplicate before build | P1 | 3 |

---

## 5. LLM Client & Provider Failures

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| L01 | Missing / invalid API key | Error or heuristic fallback; never expose key in logs/UI | P0 | 3, 4 |
| L02 | LLM timeout | Retry policy (optional) then heuristic fallback or error state | P0 | 3 |
| L03 | Provider 429 rate limit | Backoff or fallback; user-visible “busy, showing rating-sorted list” | P1 | 3, 4 |
| L04 | Provider 5xx / network error | Fallback or error; log status without dumping secrets | P0 | 3 |
| L05 | Empty LLM response body | Treat as malformed; retry once or fallback | P0 | 3 |
| L06 | LLM returns prose instead of JSON | Retry with stricter instruction; else fallback | P0 | 3 |
| L07 | LLM returns JSON wrapped in markdown fences | Strip fences then parse | P1 | 3 |
| L08 | Partial / truncated JSON (max tokens hit) | Detect parse failure; retry with smaller candidate set or fallback | P1 | 3 |
| L09 | Very high latency | UI loading state; client-side timeout aligned with server | P1 | 4 |
| L10 | LLM disabled / Phase-2 mode | Skip LLM; return heuristic candidates only | P1 | 2, 5 |

---

## 6. Response Parsing, Hallucinations & Assembly

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| R01 | Hallucinated restaurant not in candidate set | Drop entry | P0 | 3 |
| R02 | Valid `id` but wrong `name` (mismatch) | Trust `id`; use dataset name/facts | P0 | 3 |
| R03 | Valid `name` but missing/wrong `id` | Resolve by name within candidates if unique; else drop | P1 | 3 |
| R04 | Duplicate ranks or duplicate restaurants in LLM list | Dedupe by id; re-sequence ranks | P1 | 3 |
| R05 | LLM returns fewer than `top_k` items | Return what is valid; optionally backfill from heuristic remainder | P1 | 3 |
| R06 | LLM returns more than `top_k` | Truncate after validation | P1 | 3 |
| R07 | LLM invents rating/cost/cuisine different from dataset | **Ignore LLM facts**; assemble from dataset record | P0 | 3 |
| R08 | Empty `explanation` string | Show placeholder or omit explanation; still show facts | P1 | 3, 4 |
| R09 | Extremely long explanation | Truncate for UI; keep layout stable | P1 | 4 |
| R10 | Missing `summary` | OK; summary is optional | P2 | 3 |
| R11 | `summary` references non-candidate restaurants | Prefer strip/ignore summary or regenerate; don’t show false names | P1 | 3 |
| R12 | Rank field non-numeric / missing | Order by array order or drop ordering field; still validate ids | P1 | 3 |
| R13 | After dropping invalids, zero recommendations remain | Fallback to heuristic ranking of candidates | P0 | 3 |
| R14 | JSON has extra unexpected fields | Ignore extras; parse known contract | P2 | 3 |

---

## 7. Orchestration / Recommendation Service

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| S01 | Validate fails mid-request | 4xx-style error; no partial LLM spend | P0 | 2 |
| S02 | Repository throws unexpected exception | Safe error response; log stack server-side | P0 | 2, 5 |
| S03 | Candidates non-empty but LLM path fails | Heuristic fallback list + fallback flag for UI | P0 | 3, 4 |
| S04 | `top_k` > candidate count | Return all candidates (AI-ranked or heuristic) | P1 | 2, 3 |
| S05 | `top_k` > `MAX_CANDIDATES` | Cap effectively; cannot recommend outside prompted set | P0 | 3 |
| S06 | Parallel requests with different prefs | Stateless per request; no cross-contamination of candidates | P0 | 3 |
| S07 | Config values invalid at runtime (`MAX_CANDIDATES=0`) | Fail startup or clamp to sane defaults | P0 | 0, 5 |

---

## 8. Presentation & UX

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| X01 | Empty candidates | Distinct empty state + “try relaxing filters” | P0 | 2, 4 |
| X02 | LLM fallback mode | Badge/label: sorted by rating (or equivalent), not “AI ranked” | P0 | 4 |
| X03 | Hard error (misconfig, dataset missing) | Error state distinct from empty results | P0 | 4 |
| X04 | Loading while LLM runs | Disable submit; show progress; avoid blank flash | P1 | 4 |
| X05 | Long restaurant names / cuisine lists | Truncate or wrap without breaking card layout | P1 | 4 |
| X06 | Missing cost or rating in display model | Show “N/A” / hide field consistently | P1 | 4 |
| X07 | Narrow mobile viewport | Form + results usable; no horizontal overflow | P1 | 4 |
| X08 | Rapid preference changes | Latest response wins (ignore stale LLM responses) | P1 | 4 |
| X09 | Accessibility: validation errors not announced | Associate errors with fields | P2 | 4 |
| X10 | User refreshes mid-request | Safe remount; no corrupted UI state | P2 | 4 |

---

## 9. Configuration, Security & Operations

| ID | Scenario | Expected behavior | Severity | Phase |
|---|---|---|---|---|
| C01 | `.env` missing but `.env.example` present | App explains which vars are required | P0 | 0, 5 |
| C02 | API key accidentally logged | Never log secrets or full Authorization headers | P0 | 5 |
| C03 | Full prompts with user text logged verbatim | Prefer hashed prefs + counts; redact if needed | P1 | 5 |
| C04 | Budget thresholds edited incorrectly (low > high) | Validate config ordering at load | P0 | 5 |
| C05 | Prompt version mismatch between code and `prompts/` | Explicit version check or pin path | P1 | 5 |
| C06 | Disk full while writing dataset cache | Surface IO error; keep previous good cache if possible | P2 | 1 |
| C07 | Dependency / HF hub version break | Pin versions; document known-good set | P1 | 0, 5 |

---

## 10. Cross-Cutting Corner Combinations

| ID | Scenario | Expected behavior | Severity |
|---|---|---|---|
| Z01 | Impossible filters + LLM available | Do **not** call LLM; empty UX only | P0 |
| Z02 | One candidate + soft prefs | LLM may return single item; still grounded | P1 |
| Z03 | Large candidate set + slow LLM + user cancels | Cancel/ignore late response; no UI overwrite | P1 |
| Z04 | Fallback after partial hallucinated list | If all dropped → heuristic full shortlist | P0 |
| Z05 | Soft pref asks for attribute absent in data (e.g. “parking”) | Rank best-effort; avoid inventing amenities as facts in UI fields | P1 |
| Z06 | User asks for cuisine string that partially matches many tags | Filter by overlap rules; LLM ranks among matches only | P1 |

---

## Handling Matrix (Architecture Alignment)

| Condition | Primary handling |
|---|---|
| Invalid user input | Reject before data/LLM |
| Zero hard-filter matches | Empty result + relax message |
| LLM timeout / error / bad key | Heuristic ranking fallback **or** explicit error |
| Malformed LLM JSON | One stricter retry → then fallback |
| Hallucinated restaurants | Drop; backfill/fallback if none left |
| LLM fact drift (rating/cost/cuisine) | Overwrite from dataset in assembler |
| Soft preferences | Prompt-only; never invent hard filters |

---

## Suggested Test Fixtures (Priority)

Use these as automated or manual cases while implementing Phases 1–4:

1. **Happy path** — Bangalore + Italian + medium + rating ≥ 4.0 → AI-ranked list with explanations  
2. **Empty filters** — location with no rows + rare cuisine → empty state, no LLM call  
3. **Boundary budget** — cost exactly on threshold → correct band inclusion  
4. **Null rating/cost rows** — preprocess + filter do not crash  
5. **Hallucination** — parser fed unknown id → dropped  
6. **Fact override** — LLM returns wrong rating → UI shows dataset rating  
7. **Malformed JSON** — prose response → retry/fallback  
8. **LLM down** — fallback badge + rating-sorted list  
9. **MAX_CANDIDATES cap** — many matches → only N sent to prompt  
10. **Prompt injection** — `additional_preferences` tries to override system rules → still grounded JSON from candidates only  

---

## Maintenance

- Add a new row when a production/demo bug reveals an unlisted case  
- Update **Expected behavior** if architecture failure-mode policy changes  
- Keep severities in sync with test coverage in Phase 5
