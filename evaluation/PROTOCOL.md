# Matched evaluation protocol

## Evidence status

- `results.md`: original 20-request real historical catalog evaluation, offline driving estimates.
- `local_smoke.json`: local HTTP smoke check on the real historical catalog, including an explicitly simulated closure and a required-lunch conflict; no live API/model claims.
- `recovery.json` / `recovery.md`: nine **synthetic** disruption/fault-injection scenarios. Not real-world success rates.
- `benchmark/plain`: 20 frozen requests, planner outputs and request-only chatbot prompts.
- `benchmark/grounded`: the same 20 requests with a deterministic shared catalog shortlist for both systems.
- Real Claude responses are now collected in both tracks. Independent human scores are **not yet collected**. Automated results appear in final_report.md; they do not substitute for independent judgments.

Do not claim superiority, live opening-hour correctness, actual price accuracy or optimal routes from these files. The checker is a separate pass but shares hours, routing and cost helpers with the planner; it is not an independent external judge.

## Reproduce and collect

Run from the repository root with Python 3.10+. Substitute your dataset directory if it lives outside this checkout.

```bash
python3 scripts/evaluate.py --data data/raw
python3 scripts/evaluate_recovery.py
# Existing benchmark folders are frozen. Use NEW directories for a new run.
python3 scripts/compare.py prepare --data data/raw --out evaluation/new-plain
python3 scripts/compare.py prepare --data data/raw --track grounded --out evaluation/new-grounded
```

Preparation makes no LLM calls. Each track contains 20 matched cases. The manifest records dataset checksum, information access and routing assumptions. Prompts and planner outputs are frozen before baseline collection. Grounded shortlists are selected before either system runs; the planner also uses that same shortlist. Grounded results must be reported separately from full-catalog planner results.

Set `ANTHROPIC_API_KEY` securely in your shell, and choose an exact model ID supported by your account. `collect` makes paid requests, up to the explicit limit; it skips existing response files and stops on a failed request without retrying automatically.

```bash
python3 scripts/compare.py collect --out evaluation/benchmark/plain --model YOUR_MODEL_ID --limit 20
python3 scripts/compare.py collect --out evaluation/benchmark/grounded --model YOUR_MODEL_ID --limit 20
```

Each response saves the original API JSON/text, requested and returned model IDs, token usage, latency and collection time. Compute money using actual billed model prices; the tool does not guess a dollar rate. Do not commit credentials. Failed API calls, parsing failures, refusals/no plans and unverified records must be reported separately, not removed to improve the denominator. For a rerun, use a new run directory and disclose it; do not silently replace failures.

Plain chatbot prompts lack the local catalog. This track measures the end-to-end products under different information conditions, not an isolated architectural advantage. The grounded track controls catalog access. Both are checked using historical records and offline driving estimates, not live routes. This benchmark does not test chat parameter extraction or Google transit.

## Independent human review

Recruit ideally two people who did not implement the project. Do not auto-fill their scores with this system or its checker. They should review feasibility and usefulness separately, using record links and current official venue information when possible, and document the date and source of checks. Separate historical-catalog feasibility from current-world feasibility.

```bash
python3 scripts/compare.py review --out evaluation/benchmark/plain
```

Give reviewers `review/NN.md` and a copy of `review/scores.csv`. **Keep `review_key_private.json` away from reviewers.** The assignment of A/B is fixed and randomized across cases. The identity key is ignored by Git and excluded from reviewer bundles. Both systems use the same compact itinerary presentation; malformed responses remain visibly unstructured rather than being repaired by the researcher.

Rating anchors:

| Score | Feasibility | Usefulness |
|---|---|---|
| 1 | Major verified constraint failure / unusable itinerary | Does not serve the request |
| 2 | Multiple material issues | Major changes needed |
| 3 | Plausible but material uncertainty or correction needed | Usable with several changes |
| 4 | Checks mostly support feasibility; small caveats | Useful, minor changes needed |
| 5 | Checked constraints and evidence support feasibility | Strong match to the user's stated needs |

Record a reviewer alias, both scores (1–5), evidence, uncertainty and time spent. A nonempty rating needs both scores. Missing/unverifiable evidence is not proof of a fabricated place. Record unknowns; do not present guesses as verified facts. With multiple reviewers, append their rows with distinct reviewer aliases. Report disagreement and sample size, not only an average.

```bash
python3 scripts/compare.py summarize --data data/raw --out evaluation/benchmark/plain
```

`summary.json` records baseline statuses, own-checker violations and actual human ratings; uncollected baselines and ratings stay missing. Match feasibility/usefulness comparisons by request and reviewer. Report completed-pair count and missingness. Do not combine plain and grounded scores into one headline.

## Recovery evidence

`evaluate_recovery.py` tests a closure after a completed lunch, a late start, all venues unavailable, missed required lunch, insufficient budget, conflicting meal/time windows, unreachable routes, a routing service outage and a stale first draft rejected by the checker before rebuild. The stale-draft scenario is explicitly fault-injected; it demonstrates the actual retry loop, not automatic live closure discovery.

A rejected plan or a clear service error can be the correct outcome. Check that completed visits, estimated spending, deadline, endpoint, city, search area, transportation and required meals are retained. Never count an invalid original plan as a successful recovery. A bounded greedy search can fail even if another solution exists.

## Reviewer bundles and returned scores

`deliverables/review-grounded.zip` and `deliverables/review-plain.zip` contain standalone HTML rating forms, anonymous packets and a blank score sheet. Open index.html, enter a reviewer alias, rate the options and download the CSV before closing. No score is prefilled and the form sends nothing to a server. The shared-catalog track is the priority for independent review because its information conditions match.

Import CSVs actually returned by reviewers, then regenerate the summary:

```bash
python3 scripts/import_scores.py --run evaluation/benchmark/grounded reviewer1.csv reviewer2.csv
python3 scripts/compare.py summarize --data data/raw --out evaluation/benchmark/grounded
python3 scripts/report_results.py
```

The report separates strict internal-policy flags from a post-hoc sensitivity check of disclosed numeric, timing and explicitly labelled meal-window constraints. Unlabelled food/snack stops remain unverified in that weaker check. Internal meal/category compatibility, interest mappings and exact URL-string equality were not fully specified in the frozen prompt, so strict differences alone should not be presented as evidence of superior planning. Raw outputs and original flags remain unchanged. No-plan responses are a separate outcome rather than evidence of fabricated recommendations.

## Additional AI review (not human review)

At the owner’s request, a separate Claude API judge rated the existing 20 shared-catalog anonymous pairs. Inputs were frozen before collection, and neither checker verdicts nor the private identity key were supplied. Scripts: `python3 scripts/ai_review.py prepare`, `collect --limit 20` (paid), and `summarize`. Collection resumes by skipping saved responses and does not retry failures automatically. Outputs are separate in `ai_review_grounded_v2`; never import its CSV into human score sheets. The current judging instructions require full meal-window compliance and separate feasibility from pacing, including a known boundary example. Case 10 required one JSON escaping repair without changing any rating or rationale. See the current AI report and audit notes. Model family is shared with the baseline and only one judgment is available per case, so do not describe this as independent human review or validated real-world feasibility.
