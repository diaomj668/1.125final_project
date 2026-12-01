# Final demonstration guide

[Recorded demonstration (3:26)](https://www.youtube.com/watch?v=1ET_marv_z4). The guide below is a suggested seven-part rehearsal structure, not a transcript of that recording. The recording already shows the app and a simulated closure replan; a Next steps segment and clearer code-page layout remain suggested revisions.

The presentation has seven parts: Introduction 10 seconds, Pitch 30 seconds, Technology 30 seconds, Code 60 seconds, Demo 60 seconds, Risks 30 seconds and Next steps 30 seconds. Total: approximately 4 minutes 10 seconds. The timed narration is in deliverables/PRESENTATION_NOTES.md.

## Reproducible fallback

```bash
python3 -m planner.server --demo --port 8001
```

Open http://127.0.0.1:8001. Fictional venues and deterministic routes are labelled SYNTHETIC DEMO. No dataset, Claude key or paid routing service is needed. Chat/transit are unavailable. Map tiles need internet; the itinerary and checker can work without the map. Do not present synthetic venues as real recommendations.

For real data, obtain the Massachusetts metadata following README and run:

```bash
python3 -m planner.server --data data/raw
```

Form planning needs no Claude key. Internet supports geocoding and optional maps/routes/chat. The public Cloud Run demo is independent of the author's computer. Revision `massachusetts-trip-planner-00005-cf4` runs the evaluated runtime source from commit `dcafb42`; see evaluation/deployment.json for the pinned image and public smoke checks.

## Recording sequence

1. State the problem: plausible itineraries can miss constraints. Explain natural language → structured parameters → catalog planning → checker → bounded rebuilding.
2. Build one day with explicit start/end, interests, estimated budget and required Lunch. Show the historical-data notice, source records and price assumptions.
3. Inspect the map and cards. Show one factual note about a compact plan, default price or evening start. Optional bakery/cafe visits do not replace required meals.
4. Mark a chronological prefix completed and report a future stop closed. Show Original, checker finding and Revised, preserving completed visits and estimated spending. This is a simulation, not live closure discovery. Describe the actual result on screen rather than promising fixed venue names or costs.
5. Briefly show a required-meal/time conflict or a nightlife window ending before an evening visit can fit. The failed request must clear the previous pass badge/cards and explain an explicit edit.
6. State the final AI results: Planner feasibility/usefulness 4.80/3.30, Claude 4.35/3.85; usefulness preferences 2 Planner / 17 Claude / 1 tie. Explain that AI scoring is exploratory and human ratings are uncollected.
7. Close with limits and next steps: historical records, estimated costs, bounded search, independent user feedback and recording/submission completion.

For a code walkthrough, show planner/agent.py, planner/checker.py and planner/recovery.py. Explain the separation of responsibilities, failed-stop exclusion, immutable completed prefix, remaining budget and deadline. Do not spend the short video demonstrating every feature.

## Recovery contract

- Completed stops are a chronological prefix. Server-side snapshots, not client-provided itineraries, determine completed places and costs.
- On Cloud Run, private Cloud Storage snapshots expire in the app after two hours. Local in-memory sessions disappear on restart. Neither is a durable trip account.
- Current position defaults to the last completed stop or original anchor. Entered coordinates must be inside the supported Massachusetts bounds. Current time must follow completed visits and precede the deadline.
- Remaining estimated budget equals original estimated place budget minus completed costs. Actual-spending edits are not supported.
- Closed/completed places are excluded. Other days' reserved stops remain excluded. Completed required meals count toward obligations.
- The original search area, city, mode, endpoint and end time remain in force. No-plan means bounded search found no checked continuation, not proof of mathematical infeasibility.
- On success, notes consider completed visits together with the suffix. On failure, completed cards remain, the invalid suffix is not shown as checked, and the user can explicitly revise the request.

## Evidence and delivery

Use evaluation/final_report.md for the final study and evaluation/final/ for its raw evidence. The same-model AI judge is distinct from the project checker and from independent human review. Synthetic fault evidence remains in evaluation/recovery.md. The anonymous human bundle is deliverables/review-final.zip and contains blank scores.

The presentation notes are a rehearsal resource for refining the linked recording. Provide a separate slide export only if the chosen course submission format requires it. Verify the video and repository links are accessible before course submission.
