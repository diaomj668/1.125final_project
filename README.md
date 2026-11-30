# Massachusetts Trip Planner

## Live Demo

**[Open Massachusetts Trip Planner](https://massachusetts-trip-planner-687668765244.us-east1.run.app/)**

Open the link in a browser to try the planner. No installation or personal API key is required. Use the form or describe your trip in the chat, then click a recommended place to locate it on the map.

The demo runs on Google Cloud Run and does not depend on the author’s computer, Docker Desktop or a local tunnel. It can scale to zero while idle, so the first request may take longer. The public demo allows at most 20 Claude chat calls per UTC day. Form-based planning remains available when that chat allowance is exhausted. Historical data and estimated prices still require confirmation before travel. See [cloud deployment notes](deploy/CLOUD_RUN.md).


An individual MIT 1.125 Agentic Engineering project. It builds one-day or multi-day itineraries from a local Massachusetts business dataset, checks constraints, and displays stops on an interactive map. Natural-language requests are translated into structured parameters by Claude; Python selects and checks the itinerary.

## Current capabilities

- Dataset-only recommendations with record links and IDs; no LLM-generated venues.
- City constraints, five interest groups, popularity/rating/distance ranking, and daily spending estimates.
- Up to seven consecutive days and 1–12 stops per day; records are not repeated across days.
- Breakfast/lunch/dinner windows, category matching and one meal of each type per day when feasible and Food is selected.
- Recorded opening-hour, route-time, budget, meal, quality, city, radius and duplicate checks with a rebuild log.
- Bounded route reordering within sightseeing blocks; accepts only feasible improvements in total travel time. Not a global optimum.
- Walking, driving and transit through Google Routes when configured; labelled walking/OSRM fallbacks. Transit fails explicitly without Google routing.
- Google Maps stop markers, clickable cards, per-leg navigation links, and daily travel/wait totals. If Google map display authorization fails, an OpenStreetMap fallback shows catalog locations without drawing Google route geometry.

## Final-stage recovery and evidence

- Report a future stop closed or a late start, preserve completed visits, and rebuild the remaining day from the reported time and position. Before/after itineraries and checker findings are displayed. Closure reports are user input/simulations, not live verification.
- Required Breakfast/Lunch/Dinner are explicit obligations. Missing required meals prevent a checked plan; optional Food stops can still be omitted.
- Historical hours and price-tier assumptions are shown at the point of use. Price-source labels explain missing-price defaults.
- A deterministic synthetic demo runs without a dataset or paid APIs: `python3 -m planner.server --demo --port 8001`.
- [Final demo guide](FINAL_DEMO.md), [synthetic recovery evidence](evaluation/recovery.md), and [matched evaluation protocol](evaluation/PROTOCOL.md).

The two matched tracks now contain **40 real Claude responses** from `claude-sonnet-5-5`. In the shared-catalog track, the planner passed project checks on **20/20** requests and Claude on **12/20**. Request-only Claude declined all 20 requests without catalog data, so that track cannot establish an architectural advantage. **Independent human ratings remain pending.** The current AI review rates the 20 shared-catalog pairs: mean feasibility 4.60/5 planner and 4.20/5 Claude; mean usefulness 2.70/5 planner and 3.70/5 Claude. Usefulness preferences are planner 2, Claude 16, ties 2. The judge shares the baseline model, uses clarified full-meal-window instructions including a known example, and does not establish real-world feasibility or human agreement. See [current AI review](evaluation/ai_review_grounded_v2/REPORT.md). See [full results and caveats](evaluation/final_report.md) and [reviewer bundles](deliverables/README.md).

## Install and run

Use Python 3.10 or newer. Runtime Python code uses only the standard library. Docker uses Python 3.12. Internet access is needed for geocoding and optional routing/maps/chat.

Place the UCSD Google Local **Massachusetts business metadata** file at `data/raw/meta-Massachusetts.json.gz`. Source: https://mcauleylab.ucsd.edu/public_datasets/gdrive/googlelocal/ . The deployment copy includes the metadata file; the 10-core review text file is not used by the current application. This repository should document and respect the source dataset's terms.

```bash
python3 -m planner.server --data data/raw
```

Open `http://127.0.0.1:8000`. Fill the form without a Claude key. Configure environment variables for optional services:

| Variable | Purpose |
|---|---|
| ANTHROPIC_API_KEY | Server-side Claude chat requests |
| ANTHROPIC_MODEL | Account-supported model ID; current project default is claude-sonnet-5-5 |
| ANTHROPIC_BASE_URL | Optional compatible Anthropic endpoint |
| GOOGLE_MAPS_API_KEY | Backend Google Routes key |
| GOOGLE_MAPS_BROWSER_KEY | Separate Maps JavaScript website-restricted key; exposed to the browser by design |
| HOST / PORT | Listener settings; defaults 127.0.0.1 / 8000 |

See [deployment instructions](DEPLOYMENT.md) for Docker, secret input helpers and the temporary public tunnel.

A legacy CLI is also available; it supports fewer options than the web application:

```bash
python3 -m planner --data data/raw --day Saturday --days 2 --interests food,culture --budget 80 --travel straight
python3 -m unittest discover -s tests -v
python3 scripts/evaluate.py --data data/raw
python3 scripts/evaluate_recovery.py
```

The original planner evaluation uses local distance estimates without paid API calls. The separately saved matched Claude benchmark made real API calls under the same offline assumptions. Neither establishes live route or venue availability.

## Architecture and authorship

| Module | Responsibility |
|---|---|
| planner/data.py | Load and clean metadata; 87,554 of 92,520 records retained under current rules |
| planner/interests.py | Explicit category mapping, visit lengths and meal compatibility |
| planner/planner.py | Candidate scoring and constraint-aware greedy construction |
| planner/optimizer.py | Bounded feasible route-order improvement |
| planner/checker.py | Recheck itinerary against catalog and request constraints |
| planner/agent.py | Build/check/rebuild orchestration and multi-day duplicate exclusion |
| planner/routing.py | Google Routes, OSRM and labelled fallback estimates |
| planner/recovery.py | Preserve completed visits and recheck/rebuild the remaining day after user-reported disruptions |
| planner/demo.py | Synthetic venues and deterministic routing for reproducible demonstrations |
| planner/server.py | HTTP endpoints, geocoding and Claude parameter extraction |
| web/index.html | Form, chat, cards and Google/Leaflet maps |

This is a deterministic planner/checker architecture with LLM-assisted parameter extraction, not an autonomous LLM that searches and writes the entire itinerary. The project owner is responsible for reviewing, understanding and explaining all submitted code. No third-party algorithm implementation is claimed as original research.

External resources: UCSD McAuley Lab Google Local data; Anthropic Claude API; Google Routes and Maps JavaScript APIs; Google Cloud Run, Cloud Storage and Secret Manager; OpenStreetMap Nominatim and tiles; OSRM demo server; Leaflet 1.9.4 through cdnjs; Python and Docker; Cloudflare Tunnel. Google and Anthropic credentials and billing are user-provided. Links: https://www.anthropic.com/ ; https://developers.google.com/maps/documentation ; https://www.openstreetmap.org/ ; https://project-osrm.org/ ; https://leafletjs.com/ ; https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/ . UCTopic and Personalized Showcases are proposal background references, not algorithms implemented here. pandas was proposed but is not a runtime dependency.

## Evidence and limitations

See [code and content review](CODE_REVIEW.md), [evaluation results](evaluation/results.md) and [requirements audit](REQUIREMENTS_AUDIT.md). Existing tests cover planning/checking, meals, city boundaries by address text, route direction, travel modes, budget, order improvement and parsing. They do not prove live availability, globally optimal routes, or current prices.

- Metadata is a September 2021 snapshot; opening hours, closures and prices are not live verified.
- Prices are explicit assumptions: $ → 12, $$ → 25, $$$ → 50, $$$$ → 90 USD per person; missing price → 15. No current menu, admission, tax, tip, transit or parking charges are included.
- Food stops are optional unless a meal is explicitly required. Required meals cannot be silently omitted. Visit lengths and meal windows are fixed defaults; the form explains the 60-minute requirement and time conflicts.
- Multiple days are planned sequentially, each from the same starting point. There is no joint geographic clustering or hotel/continuous-trip model.
- City matching uses address text; search radius is 20 km. Walking stop legs are capped at 45 minutes; the separate final endpoint leg can exceed that cap if the day deadline permits it.
- Review-text taste personalization is deferred. User-triggered remaining-day replanning uses private two-hour Cloud Storage snapshots on Cloud Run and in-memory snapshots locally; see FINAL_DEMO.md for its contract and limits.
- Real-data planner evidence, 40 real matched Claude responses and separate synthetic recovery evidence are saved. Independent human feasibility/usefulness ratings remain pending.
- Cloud Run hosts the public demo with a private shared snapshot store, a persistent daily Claude quota and a dedicated runtime identity. The Python HTTP server and limited abuse controls remain demonstration infrastructure.


## Roadmap

Completed: multi-day dataset-grounded planning, meal windows, city restrictions, Google route/map integration, independent checks, bounded route improvement and English documentation.

Remaining for final evaluation: collect independent human ratings and add those results without replacing or rewriting the frozen model outputs. Deferred extensions: review-text taste personalization and joint multi-day geographic clustering. Long-term work: production hardening, durable user-managed trip storage and comprehensive API spending controls. Cloud hosting, two-hour snapshots and a persistent daily Claude call cap are implemented. Proposal scope changes are documented in REQUIREMENTS_AUDIT.md.
