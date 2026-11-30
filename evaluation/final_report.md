# Final evaluation evidence

Collected November 30, 2026. Single response per request from `claude-sonnet-5-5`. Each track uses the original 20 requests. All routing checks use offline driving estimates against September 2021 records. These are historical-catalog checks, not live feasibility judgments.

| Track | Planner itineraries | Planner strict pass | Claude itineraries | Claude no-plan | Claude strict pass | Claude sensitivity-check pass |
|---|---:|---:|---:|---:|---:|---:|
| plain | 20/20 | 20/20 | 0/20 | 20/20 | 0/20 | 0/20 |
| grounded | 20/20 | 20/20 | 20/20 | 0/20 | 12/20 | 15/20 |

## Interpretation

The request-only baseline declined to invent a plan without venue records. That is a cautious no-plan outcome, not evidence of hallucination and not a controlled demonstration of architectural superiority. The planner had a catalog in this track.

The grounded track controls catalog access. Both systems use the same preselected shortlist. Strict checks include internal meal/category policy, exact URL equality and interest mappings, which the frozen prompts did not fully describe. To avoid overstating failures, the post-hoc sensitivity-check column separately checks the supplied time, duration, travel, price, budget, quality, area and meal-window/repetition rules. It excludes internal category/interest mappings and exact URL-string policy. It checks explicit meal labels but leaves unlabeled snack/food stops unverified, because the frozen prompt allowed an empty meal field without spelling out its food-stop meaning. This sensitivity column is not a fully verified itinerary rate and is not the primary result. Both columns remain automated checks from the project, not independent judgments.

Grounded plans with unlabeled food stops: 5. Their meal interpretation needs independent review.

No useful-trip superiority claim follows from validity alone: a one-stop plan can pass while being less useful than a fuller plan. Independent human feasibility and usefulness ratings remain pending. The exported forms have no prefilled scores.

## Strict-rule findings

| Rule | Grounded Claude plans with this flag |
|---|---:|
| budget | 1 |
| cost | 3 |
| meal_time | 5 |
| open_hours | 1 |

## API usage

| Track | Input tokens | Output tokens | Mean latency (s) | Median latency (s) |
|---|---:|---:|---:|---:|
| plain | 10,064 | 11,690 | 4.8 | 4.89 |
| grounded | 231,996 | 55,511 | 19.18 | 17.81 |

Raw token usage includes separate cache counters in the JSON. Actual billed cost should be read from the Claude account, not inferred from an unverified model rate. Two initial setup requests returned HTTP 400 because the model deprecated temperature. Their records are preserved as collection_setup_error.json; no text generation occurred. The successful generations omit temperature and use the model default.

## Independent review and reproducibility

Human completed pairs: 0. Reviewer bundles are in deliverables/review-plain.zip and deliverables/review-grounded.zip. The private identity keys stay outside Git. Do not give reviewers the named planner/baseline outputs or private keys.

Run compare.py summarize for each track, then report_results.py after importing actual human CSVs. Frozen requests, prompts, candidate catalogs, model responses and per-case flags support reproduction. Model variability, live routing, chat parsing accuracy and current venue availability are outside this benchmark.

Synthetic recovery evidence is separate: 9/9 deliberate disruption/fault-injection scenarios. The automated test suite passed in fresh local and Docker environments. This does not convert synthetic cases into real-world success-rate evidence.

## Separate blinded AI review (not human ratings)

An external Claude API judge rated 20/20 shared-catalog A/B pairs without system identities or checker verdicts. It used the same model ID as the baseline; this is not an independent model-family or human assessment.

| System | Mean AI feasibility (1–5) | Mean AI usefulness (1–5) |
|---|---:|---:|
| planner | 4.6 | 2.7 |
| baseline | 4.2 | 3.7 |

Usefulness preferences: planner 2, baseline 16, ties 2. These are model preferences, not human votes or real-trip success rates.

Current judging instructions require each labelled meal to fit entirely within its window, separate feasibility from pacing, and avoid rewarding explanation length. The prompt includes a known breakfast-boundary example, so this is exploratory AI review rather than a held-out judge validation. See [current AI ratings, methods and limitations](ai_review_grounded_v2/REPORT.md). Human sheets remain untouched; the rated itineraries are the original frozen benchmark, not the later recovery revision.
