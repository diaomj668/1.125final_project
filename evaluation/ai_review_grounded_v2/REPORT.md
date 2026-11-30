# Blinded AI review of the shared-catalog benchmark

AI-generated judgments; these are not human ratings or verified current-world feasibility.

Completed 20/20 anonymous pairs (40 option ratings); missing 0 pairs. Judge: claude-sonnet-5-5, one API response per pair. The baseline uses this same model ID, so correlated model bias is possible.

| System | Mean AI feasibility (1–5) | Mean AI usefulness (1–5) |
|---|---:|---:|
| planner | 4.0 | 2.85 |
| baseline | 4.35 | 3.8 |

AI usefulness preferences: planner 1, baseline 17, tie 2. These are paired model preferences, not human votes or real-trip success rates.

## Method and limits

Each judge request contained the existing anonymous A/B packet, its original trip request and the full frozen historical catalog shortlist. The judge did not receive the private identity key or project-checker results. System identities were decoded only for aggregation. All inputs, hashes, raw API responses, usage, latency and unmodified ratings are saved alongside this report.

The AI judged the original frozen 20-request experiment, not a new run of the later recovery/UI version. The request-only track is not AI-rated here because the shared-catalog comparison is the controlled priority. Raw benchmark outputs and human score sheets were not modified.

**Observed judge error:** in case 01, the AI gave A feasibility 5 while treating a 10:06–11:06 breakfast as inside the 07:00–10:30 window based only on its start. It missed the end-time conflict under the full-meal-window interpretation. The rating is retained, not repaired. The frozen wording does not spell out every internal policy. See AUDIT_NOTES.md. This spot check is not exhaustive.

System labels are hidden but style may reveal authorship. Baseline packets retain explanatory notes while planner packets have no equivalent notes; this asymmetry can influence ratings, although it does not prove why the judge preferred one system. There are no live venue checks, independent model-family comparison, repeated judge runs or human agreement estimates. The first setup attempt was truncated at 2,200 output tokens; it is preserved separately. This run uniformly uses a 6,000-token cap for every case. No complete rating was discarded.

Human completed pairs remain 0. Human review files were left untouched; do not import scores_AI_ONLY.csv using import_scores.py or label these ratings as human review.

Completed-run API usage: 267,730 input tokens; 54,297 output tokens (including model thinking). The separate truncated setup response used 9,789 input and 2,200 output tokens. Dollar cost is not estimated.

## Per-case AI ratings

| Case | Planner feasibility | Planner usefulness | Baseline feasibility | Baseline usefulness |
|---|---:|---:|---:|---:|
| 01 | 4 | 3 | 5 | 4 |
| 02 | 4 | 3 | 5 | 4 |
| 03 | 4 | 3 | 4 | 4 |
| 04 | 4 | 3 | 5 | 4 |
| 05 | 4 | 2 | 4 | 4 |
| 06 | 4 | 3 | 5 | 4 |
| 07 | 4 | 3 | 4 | 4 |
| 08 | 5 | 3 | 4 | 4 |
| 09 | 4 | 3 | 2 | 2 |
| 10 | 4 | 2 | 4 | 3 |
| 11 | 4 | 3 | 5 | 4 |
| 12 | 3 | 2 | 4 | 5 |
| 13 | 4 | 3 | 5 | 4 |
| 14 | 4 | 3 | 4 | 3 |
| 15 | 4 | 2 | 5 | 4 |
| 16 | 4 | 3 | 5 | 4 |
| 17 | 4 | 3 | 2 | 3 |
| 18 | 4 | 3 | 5 | 4 |
| 19 | 4 | 4 | 5 | 4 |
| 20 | 4 | 3 | 5 | 4 |
