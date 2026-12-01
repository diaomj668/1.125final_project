# Final evaluation protocol

## Retained study

The final study consists of twenty fixed shared-catalog requests, twenty evaluated Planner outputs, twenty saved Claude baseline answers and twenty actual anonymous AI judge responses. All evidence is in `evaluation/final/`. The report is `evaluation/final_report.md`.

Each case retains request.json, catalog.json, prompt.txt, planner.json and baseline.json under final/benchmark/NN/. Catalog records are the complete shortlist supplied to both systems. Baseline responses are retained as the fixed comparison; they were not regenerated for this scoring task. The Planner outputs include factual notes shown by the application.

Routing uses the disclosed offline driving estimate, distance ×1.3 at 25 km/h rounded up. Place costs are tier estimates, including $15 for a missing tier; these are not current prices. Recorded hours are from September 2021.

## Anonymous review

A/B assignment was deterministic and withheld from the judge during collection. The judge sees anonymous itineraries, the full disclosed request and the full historical shortlist. Identity mapping and checker verdicts are withheld. One claude-sonnet-5-5 call rates both options per case. The judge shares the baseline model and is not a human reviewer.

Feasibility anchors: 1 major demonstrated failure/unusable; 2 multiple material issues; 3 plausible with material uncertainty/corrections; 4 mostly supported with small caveats; 5 supplied evidence supports the disclosed constraints. Usefulness anchors: 1 does not serve the request; 2 major changes; 3 usable with several changes; 4 useful with minor changes; 5 strong match.

The prompt separates feasibility from optional-stop count and pacing. A maximum is not a minimum. It requires labelled meals to fit fully within their windows and tells the judge not to reward prose length or claims of successful checking. A specific breakfast-boundary example is included; this is exploratory assessment, not untouched validation of the judge.

## Verification and calculation

The final report generator checks each input hash, verifies saved scores against raw responses, and recovers A/B identities by exact matching to the published named itinerary outputs before calculating means and pairwise preferences. Missing, changed or ambiguous matches fail explicitly. Means use twenty ratings per system. Preference counts are direct model choices and need not be inferred from rounded numeric scores.

```bash
python3 scripts/final_evaluation.py summarize
```

This command works from a public checkout without API calls, service credentials, the original metadata download or a private identity key. Inputs/responses/ratings remain unchanged; summary.json, scores_AI_ONLY.csv and final_report.md are regenerated. `evidence_hashes.json` records the retained evidence files. The private human-review key remains ignored by Git and is used only for importing later human ratings. Independent reviewers should receive only the anonymous bundle and should not inspect this repository, named outputs or AI ratings before scoring.

## Independent human review

Human completed pairs remain zero. `deliverables/review-final.zip` contains only anonymous packets, full constraints/catalogs, an offline HTML form and a blank human CSV. Give reviewers this bundle, not named outputs, AI scores or the private key. Download actual completed CSVs before closing the browser; the form does not send data to a server.

```bash
python3 scripts/import_scores.py --run evaluation/final/benchmark returned-human-scores.csv
```

Never import scores_AI_ONLY.csv as human ratings. The assignment text does not prescribe a reviewer count. Independently collected human evidence must be labelled and reported separately from the retained AI study.

## Limits

The request set and judging feedback informed development. There is one judge response per pair, no held-out generalization claim, and no human agreement estimate. Style and differing notes can reveal authorship. Project-checker counts are secondary and partly depend on internal category/URL/snack policies not identically disclosed in the baseline-generation prompt. Snack visits cannot replace required meals.

No live venue, price, route or event information is checked. The paired request set does not directly assess interactive closure recovery or explicit required-dinner stress cases. Synthetic recovery evidence remains separately labelled in recovery.json and recovery.md.
