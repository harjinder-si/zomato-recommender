# Budget band mapping

`cost_for_two` (from `approx_cost(for two people)`) is mapped to a budget band used as a **hard filter**.

## Rules

Configured via `BUDGET_LOW_MAX` / `BUDGET_MEDIUM_MAX` (defaults in `config/defaults.yaml`):

| Band | Rule |
|---|---|
| `low` | `cost_for_two <= BUDGET_LOW_MAX` |
| `medium` | `BUDGET_LOW_MAX < cost_for_two <= BUDGET_MEDIUM_MAX` |
| `high` | `cost_for_two > BUDGET_MEDIUM_MAX` |
| _(none)_ | cost missing / unparseable → excluded from budget filters |

Boundary values are **inclusive** on the upper bound of each band (except high, which is open-ended).

## Thresholds from data

Measured with `python -m app.inspect_data` on the local Zomato CSV cache:

| Stat | Value (INR cost for two) |
|---|---|
| p33 | ~300 |
| p50 | ~400 |
| p66 | ~500 |

| Setting | Value | Rationale |
|---|---|---|
| `BUDGET_LOW_MAX` | `300` | ≈ 33rd percentile |
| `BUDGET_MEDIUM_MAX` | `500` | ≈ 66th percentile |

Re-tune after replacing a partial CSV with the full Hugging Face file:

```bash
python -m app.inspect_data --force-refresh
```

Changing thresholds invalidates the processed JSONL cache metadata and rebuilds it on the next load.

## Related code

- `src/data/budget.py` — mapping function
- `src/data/preprocessor.py` — applies mapping during ingest
- `src/data/repository.py` — hard-filters on `budget_band`
