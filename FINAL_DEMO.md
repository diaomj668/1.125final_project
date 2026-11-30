# Final demonstration guide

## Reliable local fallback

No dataset, API keys or paid services are required for the synthetic fallback:

```bash
python3 -m planner.server --demo --port 8001
```

Open http://127.0.0.1:8001. Venues are fictional and prominently labelled SYNTHETIC DEMO. Server-side geocoding is limited to the fixed Boston demo anchor; routing is deterministic and offline. Chat and transit are intentionally unavailable in this mode. Optional map tiles/Leaflet CDN still need internet; the itinerary, form and checker work without a map. Do not present synthetic outputs as real trip recommendations or real-data evaluation.

For the real dataset, place the Massachusetts metadata file in `data/raw/` following README, or supply an external path:

```bash
python3 -m planner.server --data ../data/raw
```

Form-based planning requires no Claude key. Transit and Google maps/routes require the separately documented keys. The public demo runs on Google Cloud Run and is independent of the author’s computer. Docker remains a local fallback. Verify the intended mode and credentials before class.

## Suggested demonstration sequence

This is a suggested sequence, not an instructor-specified final presentation length.

1. State the problem: plausible-looking travel plans can violate constraints. Explain LLM parameter extraction → catalog planner → checker → bounded rebuild.
2. Build one Boston day with Food and Culture, $80, 10:00–20:00, four stops, required Lunch. Show record links, estimated costs and historical data notice.
3. Mark the first visit completed using the chronological prefix selector. Use its end time as current time. Report a later stop closed and click **Check original and replan**.
4. Show the original itinerary, `[unavailable]` finding, unchanged completed card, remaining budget and replacement itinerary/map. Closures are user reports or simulations, not live API discoveries.
5. Select required Lunch with a compatible time range, then change the range to 15:00–17:00. Show the new pre-submit conflict warning, which preserves the obligation and asks for an explicit edit. Show server-side rejection and route outage/no-plan behavior from saved synthetic evidence without implying live outages.
6. Present the real 20-request planner results separately from synthetic recovery results. Show the collected matched Claude outputs: shared-catalog project checks pass 20/20 planner and 12/20 Claude. Explain that request-only Claude declined without records. Independent human ratings remain pending. Separately show the AI review: 20 pairs, mean feasibility 4.60/5 planner versus 4.20/5 Claude and mean usefulness 2.70/5 versus 3.70/5, preference 2 planner / 16 Claude / 2 ties. Disclose same-model bias and the known-example judging instructions.
7. Explain limits: 2021 records, assumed price tiers, shared checker helpers, bounded search and no guaranteed optimality. Taste personalization and joint multi-day clustering are deferred in favor of recovery and evidence.

## Replanning contract

- On Cloud Run, private Cloud Storage snapshots preserve saved plans for two hours across restarts. Local mode without GCS_SESSION_BUCKET keeps up to 100 snapshots in memory and loses them on restart. The returned random plan ID is needed to replan.
- Completed stops are a chronological prefix. The server uses its saved stops/costs, not client-provided itineraries. Previously completed stops cannot be undone within a revised snapshot.
- Current position defaults to the last completed place or original anchor. Optional entered coordinates must fall in the Massachusetts demo bounds. Time must follow completed visits and not exceed the original deadline.
- Remaining estimated budget is the original place budget minus completed estimated place costs. Actual spending edits are not yet supported.
- Closed and previously visited places are excluded. Stops assigned to other days remain reserved. Required meals already completed count toward the daily obligation.
- Search radius remains centered on the original anchor even when current position changes. Endpoint, city, mode and deadline are retained.
- A failed recovery shows completed visits and a clear no-checked-continuation result; it does not show the invalid original as a checked plan. The original saved snapshot remains available for another attempt. Explicit request edits require building a new plan.
- Reports show the latest event; automated evidence JSON preserves per-scenario before/after data. Sessions are not durable trip storage.

## Presentation and supporting deliverables

The seven-slide final presentation is saved in the project owner’s Spaces library as **Massachusetts Trip Planner — Final Demonstration**. It covers architecture, the closure workflow, matched methods, reliability, actual automated comparison results and limitations. It can be exported to PowerPoint from its viewer. The English speaking outline is in `deliverables/PRESENTATION_NOTES.md`.

Reviewer bundles in `deliverables/` contain anonymous offline HTML forms and blank score sheets. Give these to independent reviewers and import only CSVs actually returned by them. No human scores have been generated.

## Additional verified recovery example

Harvard Square to Fenway Park, Saturday, 10:00–20:00, walking, $70, required Lunch. Simulate Border Cafe closed with no visits completed. The updated bounded recovery compares restaurant alternatives rather than accepting the first short valid itinerary: Harvard Square → Russell House Tavern → Harvard Yard → Pinocchio’s Pizza & Subs, $67 estimated, then the fixed Fenway endpoint. Record hours remain historical and closures are explicitly simulated.
