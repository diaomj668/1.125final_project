# AI review of the shared-catalog benchmark

Current AI-generated ratings; not human ratings or verified real-world feasibility.

Completed 20/20 anonymous pairs (40 option ratings); missing 0. Judge: claude-sonnet-5-5. The same original frozen itineraries are reviewed; no new itineraries were generated.

| System | Mean AI feasibility (1–5) | Mean AI usefulness (1–5) |
|---|---:|---:|
| planner | 4.60 | 2.70 |
| baseline | 4.20 | 3.70 |

Usefulness preferences: planner 2, baseline Claude 16, ties 2.

## Scoring method

Each judge request contains the anonymous A/B itineraries, original travel request and full frozen historical catalog shortlist. The private system-identity mapping and project-checker verdicts are withheld. Identities are decoded only for aggregation. Both systems use the same 1–5 scoring anchors.

Labelled meals must fit entirely within their meal window. Feasibility is assessed separately from pacing: fewer optional stops or long idle gaps are not themselves constraint violations. Usefulness considers interests, pacing, idle time and travel. Explanation length and claims of successful checking are not evidence of itinerary quality.

## Totals and calculation

Planner feasibility: 92 / 20 = 4.60; usefulness: 54 / 20 = 2.70.

Baseline Claude feasibility: 84 / 20 = 4.20; usefulness: 74 / 20 = 3.70.

## Limits and audit

This judge uses the same model ID as the baseline and only one judgment per pair. System labels are hidden, but writing style and unequal explanatory notes can influence ratings. No current hours, prices, live routes, human agreement or judge reliability are established.

The judging instructions include a known 10:06–11:06 breakfast example to clarify the full-meal-window rule. This is an exploratory assessment, not a held-out validation of the judge or evidence that the planner improved. See [method and audit notes](AUDIT_NOTES.md).

Pair 10 required only JSON escaping repair of a quoted word in a rationale. The original response and repair record remain available. No scores or rationale content were changed. All raw responses, frozen input hashes, per-option ratings and calculations are saved alongside this report.

Completed human pairs: 0. Human score sheets remain untouched; do not import scores_AI_ONLY.csv as human review.

API usage for this review: 277,150 input tokens and 50,534 output tokens (including thinking). Dollar cost is not estimated.

## Per-case AI ratings

| Case | Planner feasibility | Planner usefulness | Baseline feasibility | Baseline usefulness |
|---|---:|---:|---:|---:|
| 01 | 5 | 3 | 2 | 3 |
| 02 | 5 | 3 | 5 | 4 |
| 03 | 5 | 3 | 5 | 4 |
| 04 | 5 | 3 | 5 | 4 |
| 05 | 4 | 2 | 4 | 4 |
| 06 | 4 | 3 | 4 | 4 |
| 07 | 5 | 3 | 4 | 4 |
| 08 | 4 | 3 | 3 | 4 |
| 09 | 4 | 4 | 2 | 3 |
| 10 | 5 | 2 | 5 | 3 |
| 11 | 5 | 3 | 5 | 4 |
| 12 | 5 | 2 | 5 | 4 |
| 13 | 5 | 3 | 5 | 4 |
| 14 | 4 | 3 | 4 | 3 |
| 15 | 4 | 2 | 5 | 4 |
| 16 | 5 | 3 | 5 | 4 |
| 17 | 5 | 2 | 2 | 3 |
| 18 | 4 | 2 | 5 | 4 |
| 19 | 5 | 3 | 5 | 3 |
| 20 | 4 | 2 | 4 | 4 |
