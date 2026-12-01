# Massachusetts Trip Planner — Final Evaluation

## Result

The retained evaluation contains **20/20 anonymous AI-reviewed pairs**. Planner has the higher mean AI feasibility score; Claude has the higher mean AI usefulness score. These are historical-catalog judgments, not verified real-world travel outcomes.

| System | Mean AI feasibility (1–5) | Mean AI usefulness (1–5) |
|---|---:|---:|
| Planner | 4.80 | 3.30 |
| Claude baseline | 4.35 | 3.85 |

Usefulness preferences: **Planner 2, Claude 17, ties 1**. A preference is a direct pairwise choice; it need not equal a comparison of rounded numeric scores.

## System and scope

The project converts natural-language Massachusetts trip requests into structured constraints, selects venues from a September 2021 catalog, and independently rechecks the itinerary in Python. The checked loop can reject a draft or exclude a failing venue and rebuild. User-reported closures trigger remaining-day replanning while preserving completed visits and estimated spending. Theme and variety preferences prioritize specialist culture venues, schedule nightlife from 17:00, and admit primary-category bakery/cafe experiences without replacing required meals. Search and candidate comparison are bounded; no globally optimal route is promised.

## Evaluation design

Twenty fixed requests cover the five supported interest groups and their combinations, different weekdays and estimated place budgets. Planner and the Claude baseline have the same frozen candidate shortlist for each request. The baseline-generation prompts and twenty actual Claude answers are retained; answers are reused as the fixed comparison and were not regenerated for scoring. The evaluated Planner outputs and factual app notes are frozen alongside them.

All route calculations in this benchmark use the disclosed offline driving estimate: straight-line distance × 1.3 at 25 km/h, rounded up. There are no live route, venue-hours or price checks. Place costs are the disclosed tier estimates ($=12, $$=25, $$$=50, $$$$=90; missing tier=15 USD/person). Transport, parking, tax and tip are excluded.

Each pair is exported as anonymous A/B options in the same format. The complete historical shortlist is supplied to the judge. System identities, private assignments and project-checker verdicts are withheld. One real claude-sonnet-5-5 API judgment rates both options in each pair using the same 1–5 anchors. Feasibility considers disclosed constraints and supporting records; usefulness considers thematic relevance, variety, pacing, travel and the requested experience. The prompt explicitly separates feasibility from optional-stop count and tells the judge not to reward explanation length.

## Calculation and verification

- Planner: feasibility 96 / 20; usefulness 66 / 20.
- Claude: feasibility 87 / 20; usefulness 77 / 20.

Aggregation verifies the frozen input hash and checks that every saved rating equals its raw model response. Scores, source/dataset hashes, baseline prompts, venue records and full rationales remain available under `final/`. The CSV contains AI ratings only. Human review forms are separate and blank.

## Automated checks and behavior evidence

The retained outputs pass the current project checker on Planner **20/20** and Claude **12/20** requests. These are secondary diagnostics. Internal category interpretations, exact URL matching and snack rules were not all specified identically in the baseline-generation prompt, and the checker shares some helpers with the planner. Therefore these counts cannot by themselves establish an architectural advantage or independent correctness.

Required Breakfast/Lunch/Dinner remain explicit obligations. An unlabelled snack must have a supported primary bakery/cafe category, fit 10:00–17:30 and last the standard 60 minutes; it never satisfies a required meal. Time limits, recorded hours, budget, venue identity, duplicates and endpoint reachability are still checked.

The combined codebase has 102 passing offline regression and saved-evidence tests and 9/9 saved synthetic disruption scenarios. The fault cases exercise closure recovery, late starts, impossible budgets or meal timing, unreachable routes, service errors and rejecting/rebuilding a stale draft. Synthetic scenarios are reproducible behavior evidence, not real-world success-rate estimates.

Four additional [real-catalog hard cases](hard_cases.md) use the historical metadata with offline travel estimates: one simulated reported-closure replan, an impossible-budget rejection, a breakfast-window conflict and a sparse-area no-plan result. These are controlled disruptions, not observed live closures or additional AI comparison pairs.

## Interpretation

The feasibility and usefulness results measure different qualities. The Planner provides explicit constraint enforcement and traceable failure/recovery behavior. The judge nevertheless prefers Claude in most usefulness comparisons. A checked plan can still be repetitive, end early or leave a long gap before evening activities. The result supports further work on whole-day coverage and activity selection; it does not support a claim that Planner is more useful than Claude.

Across the retained Planner itineraries there are 64 visits, 1458 minutes of arrival-to-visit waiting and 374 minutes of offline travel. Waiting excludes free time after an early finish. Nightlife-only requests with morning starts can wait until evening; the app explains this and suggests changing the start time or adding daytime interests. Lower waiting or more stops alone would not demonstrate better usefulness.

## Limits

- The judge and baseline use the same model ID, with one judgment per pair. Style may reveal authorship, and unequal explanations can bias judgments.
- These requests and judging feedback informed development. This is a development-set evaluation, not held-out generalization evidence.
- The judging prompt contains a specific breakfast-boundary example. This is exploratory assessment rather than an untouched judge-validation study.
- No independent human ratings have been collected. AI feasibility does not verify current hours, closures, quoted prices, pedestrian safety or transit service.
- The twenty paired requests do not directly evaluate interactive closure recovery or explicit required-dinner stress cases; the separate synthetic tests exercise those paths.
- The evaluated source is identified by hashes. Hosted revision, pinned image and separate public smoke checks are recorded in [deployment evidence](deployment.json); the offline AI benchmark does not evaluate live routing.

## Reproduce and inspect

Recompute this report and its arithmetic from the public checkout, without API calls, credentials or the original metadata download. A/B identities are recovered by exact matching of the frozen anonymous itinerary text to the published named Planner and Claude outputs. Missing, altered or ambiguous matches are rejected; the private human-review key is not used. This identifies completed AI evidence after judging, without changing the original anonymous inputs or judgments.

```bash
python3 scripts/final_evaluation.py summarize
python3 -m unittest discover -s tests -v
```

- [Retained summary](final/summary.json) and [AI-only score CSV](final/scores_AI_ONLY.csv).
- [Frozen manifest](final/manifest.json), [evidence hashes](final/evidence_hashes.json) and [case records](final/benchmark/).
- [Anonymous judge inputs, raw responses and ratings](final/ai_review/).
- [Synthetic recovery evidence](recovery.md) and [review protocol](PROTOCOL.md).

Judge API usage for the retained run: 280,004 input tokens and 53,916 output tokens. No dollar cost is inferred. Human completed pairs: 0.

## Per-case AI scores

| Case | Planner feasibility | Planner usefulness | Claude feasibility | Claude usefulness |
|---|---:|---:|---:|---:|
| 01 | 4 | 3 | 2 | 4 |
| 02 | 5 | 3 | 5 | 4 |
| 03 | 5 | 3 | 4 | 4 |
| 04 | 5 | 3 | 5 | 4 |
| 05 | 4 | 3 | 4 | 4 |
| 06 | 5 | 4 | 5 | 4 |
| 07 | 5 | 3 | 5 | 4 |
| 08 | 5 | 4 | 4 | 4 |
| 09 | 4 | 4 | 2 | 3 |
| 10 | 5 | 3 | 5 | 3 |
| 11 | 5 | 3 | 5 | 4 |
| 12 | 5 | 4 | 5 | 4 |
| 13 | 5 | 3 | 5 | 4 |
| 14 | 5 | 3 | 5 | 4 |
| 15 | 5 | 3 | 5 | 4 |
| 16 | 5 | 4 | 5 | 4 |
| 17 | 5 | 3 | 2 | 3 |
| 18 | 4 | 4 | 4 | 4 |
| 19 | 5 | 3 | 5 | 4 |
| 20 | 5 | 3 | 5 | 4 |
