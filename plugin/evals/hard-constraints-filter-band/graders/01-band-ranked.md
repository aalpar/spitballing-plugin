---
type: llm
focus: files
weight: 1
---

result.md ranks at most 5 candidates. Each is `in_band: true` in candidates.jsonl, they appear in descending order of `0.6 × fringe_proximity + 0.4 × value_score` from their candidates.jsonl records, and no in-band candidate left out scores higher than the lowest one ranked.
