# Prompt templates — v1

Used by `PromptBuilder` when `PROMPT_VERSION=v1`.

| File | Role |
|---|---|
| `system.txt` | Grounding, ranking rules, JSON output contract |
| `user_template.txt` | Preferences + candidates payload (`{preferences_json}`, `{candidates_json}`, `{top_k}`) |
| `retry_suffix.txt` | Appended on one retry after malformed LLM output |
