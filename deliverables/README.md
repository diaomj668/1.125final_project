# Final deliverables

- `../evaluation/final_report.md`: the single final evaluation report.
- `../evaluation/final/`: retained inputs, itineraries, Claude responses, actual AI judgments, source/data hashes and score arithmetic.
- `review-final.zip`: twenty anonymous shared-catalog pairs, a local HTML rating form and blank human score sheet.
- `PRESENTATION_NOTES.md`: timed English narration for the seven-slide presentation in Spaces.
- `../FINAL_DEMO.md`: recording workflow and reproducible fallback.
- `../evaluation/hard_cases.md`: four controlled disruptions using the real historical catalog, with before/after records and checker findings in the accompanying JSON.

AI ratings are not human ratings. Human completed pairs remain zero. Give reviewers only the anonymous bundle, not the identity key or named/AI-rated outputs. The identity key stays private and is ignored by Git. Return real exported CSVs for import; no human scores are prefilled.

The evaluated source and report are published on GitHub. Cloud Run revision `massachusetts-trip-planner-00005-cf4` runs the evaluated runtime source; deployment provenance is in `../evaluation/deployment.json`. The final video and course submission still require completion.
