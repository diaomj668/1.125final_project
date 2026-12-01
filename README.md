# Massachusetts Trip Planner

An individual MIT 1.125 Agentic Engineering project for planning Massachusetts trips under time, travel, meal and estimated place-budget constraints. Claude translates a natural-language request into structured parameters. Python selects catalog venues, checks the proposed itinerary and can rebuild the remaining day after a user-reported disruption.

## Live demo

[Open Massachusetts Trip Planner](https://massachusetts-trip-planner-687668765244.us-east1.run.app/)

[Watch the recorded project demonstration (3:26)](https://www.youtube.com/watch?v=1ET_marv_z4) — project overview, checker/rebuild code, live app interaction, simulated closure recovery and results/limitations.

The demo runs on Google Cloud Run independently of the author's computer. No personal API key or installation is required. A cold start may take longer. Public chat is limited to 20 Claude calls per UTC day; form planning remains available when that allowance is exhausted. The evaluated source is identified by hashes in the final evidence. Cloud Run revision `massachusetts-trip-planner-00005-cf4` serves that runtime source; deployment provenance and public smoke checks are recorded in [deployment evidence](evaluation/deployment.json).

**Data notice:** venues and recorded hours come from September 2021. Costs are assumptions derived from price tiers, not current quotes. Confirm hours, closures and prices before visiting.

To try the core workflow:

1. Use the form: leave Start blank for Boston Common, choose Saturday, Walking, 10:00–20:00, Food + Culture, a $120 estimated place budget, up to four stops and required Lunch. Click **Build plan**. Alternatively, describe your trip in chat, review the filled fields, then build.
2. Inspect the stop cards, map, source records and plan notes. Exact places and times depend on routing and the available catalog.
3. In **Replan the remaining day**, mark completed visits in order, set a current time after those visits and report a future stop closed. Compare Original → Checker findings → Revised. This simulates a closure; the app does not detect live closures.

## What works

- One to seven consecutive days, one to twelve stops per day, city/radius limits, five interest groups and per-day estimated place budgets. Days start at the same anchor and do not repeat venue records.
- Walking, driving and transit through Google Routes when configured; labelled distance/OSRM fallbacks. Transit fails explicitly without a supported routing service.
- Separate planning, checking and bounded rebuilding, with venue IDs, recorded hours, source links and attempt logs.
- Required Breakfast/Lunch/Dinner remain obligations. Each meal must fit fully in its window and last 60 minutes. Missing required meals prevent a checked plan.
- Optional daytime snack/cafe visits require a supported primary category, fit 10:00–17:30 and last the standard 60 minutes. They never replace required meals; a secondary Cafe tag on a park or other facility does not qualify.
- Specialist culture preference, activity-family variety and nightlife scheduling from 17:00. The form explains incompatible evening windows and daytime left free before nightlife.
- At most two additional checker-approved candidates for weak theme/coverage, repetition or long gaps. This is bounded search, not global optimization.
- Closure/late-start recovery preserves completed visits and their estimated spending, and retains the endpoint, city, mode and deadline. Closures are user reports/simulations, not live detection.
- Map/card interaction, per-leg directions and daily travel/wait totals. An OpenStreetMap catalog map is available when Google map display authorization is unavailable.

Historical hours and estimated prices are disclosed at the point of use. Plan notes explain compact early finishes, missing interests, evening starts and default prices. Per-stop status chips distinguish **Verified** (matches the 2021 record only), **Estimated** (travel and price assumptions) and **Unknown** (missing prices). Current closures, events and current hours remain unknown and are disclosed once per plan.

Selected meals must fit a full 60-minute visit inside both the trip's time range and the relevant meal window:

| Required meal | Meal window | Latest possible meal start, before travel/opening-hour checks |
|---|---|---|
| Breakfast | 07:00–10:30 | 09:30 |
| Lunch | 11:30–14:30 | 13:30 |
| Dinner | 17:30–20:30 | 19:30 |

Enough time alone does not guarantee a suitable restaurant: travel, recorded hours, estimated budget and the stop cap must also fit. For example, a 10:00 departure cannot include required Breakfast. Change the request explicitly; required meals are never silently removed. Interest coverage, variety and pacing are preferences rather than guaranteed quotas. “Dataset checks passed” refers to the supplied records and routing assumptions, not current venue availability.

## Final evaluation

Twenty shared-catalog requests received twenty complete anonymous AI judgments using `claude-sonnet-5-5`.

| System | AI feasibility /5 | AI usefulness /5 |
|---|---:|---:|
| Planner | 4.80 | 3.30 |
| Claude baseline | 4.35 | 3.85 |

Usefulness preferences: **Planner 2, Claude 17, ties 1**. Planner has the higher mean AI feasibility score; Claude has the higher mean usefulness score. These are exploratory model judgments, not human ratings or verified current-world feasibility. The judge shares the baseline model, the requests informed development, and explanation/style may influence ratings. Independent human ratings remain uncollected.

[Read the final report](evaluation/final_report.md), [inspect the retained evidence](evaluation/final/README.md), or [use the anonymous reviewer bundle](deliverables/README.md). The code has 102 passing offline tests and 9/9 saved synthetic disruption cases. Synthetic tests demonstrate specific behaviors, not real-world success rates.

Four real-catalog hard cases (in [hard_cases.md](evaluation/hard_cases.md)) use the saved metadata with straight-line travel estimates: a simulated closure of a catalog venue that drops the reported-closed lunch stop and rebuilds from checked alternatives, and three rejection cases (impossible $3 budget, breakfast after the window, a sparse 5 km nightlife area). These are controlled disruptions, not observed live closures. The budget rejection reports the missing lunch it causes, not the budget itself.

## Install and run

Use Python 3.10 or newer; runtime Python code uses only the standard library. Docker uses Python 3.12.

Clone the repository and run the following commands from its root:

```bash
git clone https://github.com/diaomj668/1.125final_project.git
cd 1.125final_project
```

A deterministic fallback needs no dataset or paid services:

```bash
python3 -m planner.server --demo --port 8001
```

Open `http://127.0.0.1:8001`. This mode uses prominently labelled fictional venues and offline routes; chat and transit are unavailable. Optional map tiles need internet. It is not a real recommendation or real-data evaluation.

For the historical catalog, obtain the Massachusetts business metadata from the [UCSD Google Local dataset](https://mcauleylab.ucsd.edu/public_datasets/gdrive/googlelocal/) and place `meta-Massachusetts.json.gz` in `data/raw/` (create the directory if needed). Keep it compressed. Review-text files are not required. The large metadata file is not in Git; respect the source dataset's terms. The [evaluation manifest](evaluation/final/manifest.json) records its SHA-256 and the evaluated source-file hashes.

```bash
python3 -m planner.server --data data/raw
```

Open `http://127.0.0.1:8000`. Form planning requires no Claude key. Geocoding and optional services need internet.

Export optional service credentials in the shell before starting the server, then restart it after configuration changes. A direct `python3 -m planner.server` launch does **not** load a `.env` file automatically. Do not commit credentials. Without paid services, walking uses labelled distance estimates and driving can use OSRM or a labelled estimate; transit requires Google Routes. [Synthetic demo mode](#install-and-run) remains the option without external planning services.

| Environment variable | Purpose |
|---|---|
| ANTHROPIC_API_KEY | Server-side chat extraction |
| ANTHROPIC_MODEL | Account-supported model; project default claude-sonnet-5-5 |
| ANTHROPIC_BASE_URL | Optional compatible endpoint |
| GOOGLE_MAPS_API_KEY | Backend Google Routes key |
| GOOGLE_MAPS_BROWSER_KEY | Separate website-restricted Maps JavaScript key, public by design |
| HOST / PORT | Listener, default 127.0.0.1 / 8000 |

See [Docker/local setup](DEPLOYMENT.md) and [Cloud Run deployment](deploy/CLOUD_RUN.md). Secrets must remain outside source files. The public service's chat limit is a request cap, not a guaranteed dollar cap.

## Verify and reproduce

```bash
python3 -m unittest discover -s tests -v
python3 scripts/evaluate_recovery.py --out /tmp/recovery.json
```

These checks use synthetic fixtures or inspect saved evidence and need no real dataset, API credentials or paid calls. The recovery command writes its JSON and Markdown results outside the checkout.

To rerun the four real-catalog hard cases, first obtain the metadata as described above. This command needs the real dataset but uses offline travel estimates and makes no API calls:

```bash
python3 scripts/hard_cases.py --data data/raw --out /tmp/hard_cases.json
```

For the retained AI study, inspect the [score CSV](evaluation/final/scores_AI_ONLY.csv), [summary](evaluation/final/summary.json), [raw anonymous judgments](evaluation/final/ai_review/) and [evidence hashes](evaluation/final/evidence_hashes.json). [The protocol](evaluation/PROTOCOL.md) explains inputs, score anchors and limits. Twenty scores per system produce the reported means; the report also shows each case and the score totals.

Recompute the retained AI report from the public checkout:

```bash
python3 scripts/final_evaluation.py summarize
```

This command works without the original metadata file, service credentials or the private human-review key. It verifies frozen input hashes and saved scores against raw model responses, then identifies A/B options by exact matching to the already-published named itinerary outputs. Missing or ambiguous matches fail explicitly. It regenerates the report, summary and AI-only score CSV; it does not generate new itineraries or ratings. The anonymous human-review bundle still excludes identities and AI scores; reviewers should use that bundle without inspecting named outputs or this repository.

A legacy CLI is also available with fewer options than the web app:

```bash
python3 -m planner --data data/raw --day Saturday --days 2 --interests food,culture --budget 80 --travel straight
```

## Where to start reading

If you have 15 minutes, read these three files in order:

1. [planner/agent.py](planner/agent.py): `plan_with_checks` is the main loop. It builds a draft, improves the route, checks it, and excludes failing places before rebuilding, with at most five attempts.
2. [planner/checker.py](planner/checker.py): `check_itinerary` verifies the draft against the raw records, recorded hours, travel, meals, budget and the deadline. It returns each violation with the stop it concerns.
3. [planner/recovery.py](planner/recovery.py): `replan_remaining` keeps completed visits and their estimated spending fixed, then replans only the rest of the day.

Web behaviour lives in [web/index.html](web/index.html); the HTTP endpoints are in [planner/server.py](planner/server.py).

## Architecture

| Module | Responsibility |
|---|---|
| planner/data.py | Load/clean metadata; 87,554 records retained under current rules |
| planner/interests.py | Category eligibility, visit lengths and meal/snack compatibility |
| planner/preferences.py | Theme relevance, variety, candidate ranking and factual notes |
| planner/planner.py | Candidate scoring and constraint-aware construction |
| planner/optimizer.py | Bounded feasible route reordering |
| planner/checker.py | Recheck records, hours, travel, meals, budget and request limits |
| planner/agent.py | Build/check/rebuild orchestration and cross-day duplicate exclusion |
| planner/recovery.py | Preserve completed visits and replan the remaining day |
| planner/routing.py | Google Routes, OSRM and labelled estimates |
| planner/cloud_state.py | Private shared snapshots and atomic daily chat quota |
| planner/server.py | HTTP endpoints, geocoding and Claude parameter extraction |
| web/index.html | Form, chat, itinerary cards, explanations and maps |

Claude extracts request parameters; it does not invent the venues returned by the application. The planner builds candidates from catalog records, and the checker returns concrete violations before a bounded rebuild. Completed visits and estimated spending are preserved when recovery replans the suffix. The checker is a separate component but shares helpers with the planner, so its verdicts are not independent evaluation evidence.

## Resources and limits

External resources include [UCSD McAuley Lab Google Local data](https://mcauleylab.ucsd.edu/public_datasets/gdrive/googlelocal/), [Anthropic Claude](https://www.anthropic.com/), [Google Maps/Routes](https://developers.google.com/maps/documentation), Google Cloud Run/Cloud Storage/Secret Manager, [OpenStreetMap](https://www.openstreetmap.org/), [Nominatim](https://nominatim.org/) for place-name lookup, [OSRM](https://project-osrm.org/), [Leaflet](https://leafletjs.com/) 1.9.4 via cdnjs, Python, Docker and optional [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/).

- The catalog is a September 2021 snapshot; current hours, closures and prices are unverified.
- Costs are explicit per-person assumptions: $→12, $$→25, $$$→50, $$$$→90; missing price→15 USD. Transport, parking, tax and tip are excluded. Unknown prices are not verified free admission.
- City matching uses address text and search radius is 20 km. Walking stop legs are capped at 45 minutes; the final endpoint leg may exceed this if the deadline permits it.
- Maximum stops is a cap, not a target. Compact plans may end early. Evening activities can leave long daytime gaps, which remain visible.
- Days are planned sequentially from the same start. Review-text personalization, joint multi-day clustering and continuous lodging/travel are not implemented.
- Cloud Run uses private two-hour snapshots; local mode uses memory and loses sessions on restart. These are not durable user trip accounts.
- The HTTP server and abuse controls are demo infrastructure; there is no persistent global Routes spending cap.

See [final demo guide](FINAL_DEMO.md), [requirements status](REQUIREMENTS_AUDIT.md), and [code/content review](CODE_REVIEW.md). The recorded demonstration is linked above, and the evaluated runtime source is deployed to the public service. Independent user feedback, any presentation refinements and final course submission remain pending; publication here does not establish course submission.
