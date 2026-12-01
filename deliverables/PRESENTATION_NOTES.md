# Four-minute presentation rehearsal script

[The recorded demonstration (3:26)](https://www.youtube.com/watch?v=1ET_marv_z4) is available. This longer rehearsal script is not its transcript; it includes a Next steps segment to cover the supplied seven-part rubric.

This script accompanies the seven-slide **Massachusetts Trip Planner — Final Demonstration** in Spaces. It follows the supplied seven-part video rubric. The requested segment lengths sum to **4 minutes 10 seconds (250 seconds)**. The narration is approximately 515 words; rehearse with the screen actions included. Recording cues and sources are not spoken.

## 1. Introduction — 0:00–0:10 · 10 seconds

Hi, I’m Mingjiao Diao. This is Massachusetts Trip Planner, my individual MIT 1.125 project for building, checking and repairing travel itineraries.

**Recording cue:** Show slide 1. Introduce yourself and the project; do not read the date.

**Sources:** https://github.com/diaomj668/1.125final_project

## 2. Pitch — 0:10–0:40 · 30 seconds

Visitors planning a Massachusetts day trip have to coordinate places, opening hours, travel, meals and a budget. A convincing itinerary can still fail one of those constraints, and a closure creates more work. My planner makes the requirements explicit, checks a proposed route against a historical catalog, and explains what failed. It can then rebuild the remaining day while keeping the original limits.

**Recording cue:** Show slide 2. Explain the traveler’s problem before describing the solution. ‘Checked’ refers to historical records and explicit assumptions.

**Sources:** README.md; planner/checker.py; planner/recovery.py

## 3. Technology — 0:40–1:10 · 30 seconds

Claude Sonnet 5.5 translates the user’s request into structured parameters. Python chooses actual places and checks the itinerary. The catalog is Google Local business data for Massachusetts, captured in September 2021. Google Routes supplies travel estimates, while Leaflet displays catalog locations on OpenStreetMap. Docker runs the application on Google Cloud Run, with secrets in Secret Manager and temporary sessions in private Cloud Storage.

**Recording cue:** Show slide 3. Distinguish language parsing from venue selection and validation. Keep infrastructure to one sentence.

**Sources:** README.md; planner/server.py; planner/planner.py; planner/checker.py; planner/routing.py; https://mcauleylab.ucsd.edu/public_datasets/gdrive/googlelocal/; https://docs.cloud.google.com/run/docs

## 4. Code — 1:10–2:10 · 60 seconds

The key control loop is plan_with_checks in planner slash agent dot py. It builds a draft from catalog records, improves its route, and sends the result to check_itinerary. The checker tests recorded hours, travel, required meals, budget and the end deadline. A passing itinerary is returned with its attempt log. When a violation identifies a stop, the loop excludes that place and tries again, with at most five attempts. Whole-plan failures can stop the search. Recovery adds another layer in recovery dot py. Completed visits stay fixed, their costs are subtracted, and the remaining request starts from the reported time and position. A checked continuation is then sought without silently relaxing obligations. Failure to find one does not prove none exists.

**Recording cue:** 0–20 sec: show slide 4 and open planner/agent.py at plan_with_checks. 20–40 sec: open planner/checker.py at check_itinerary; point to actual checks. 40–60 sec: show planner/recovery.py where completed visits, remaining budget and remaining request are constructed. Slide excerpt is abridged and comments mark omissions.

**Sources:** planner/agent.py:46–66; planner/checker.py:check_itinerary; planner/recovery.py:replan_remaining

## 5. Demo — 2:10–3:10 · 60 seconds

Here is the application running the evaluated source. I request a Saturday walking trip from Harvard Square to Fenway Park, with a seventy-dollar place budget and required lunch. I build the plan and inspect the stops, map, source records and estimates. Then I mark visits completed and report a future stop as closed. This is a simulated user report, not a verified closure. The panel shows the original route, the checker finding and the revised route. Completed visits stay fixed, while remaining meals, budget and the deadline are checked. I describe the actual revised stops and costs on screen. Finally, I change the time range so a required meal cannot fit, and show the explicit conflict without an old success badge.

**Recording cue:** Use the verified Cloud Run revision `massachusetts-trip-planner-00005-cf4`, or the evaluated local source; deployment evidence is in evaluation/deployment.json. Record the map/cards and actual returned values. Show Original → Checker findings → Revised. Pick a future venue actually present in the plan rather than promising a particular restaurant. Closure is simulated. Finish with the meal/time conflict.

**Sources:** FINAL_DEMO.md; planner/recovery.py; planner/server.py; web/index.html

## 6. Risks — 3:10–3:40 · 30 seconds

The catalog is from 2021, and costs are price-tier estimates. Travelers must confirm current details. The final AI review gives Planner feasibility and usefulness 4.80 and 3.30, versus Claude 4.35 and 3.85. Claude is preferred for usefulness in seventeen of twenty pairs. This is one same-model judge on development requests, not human validation. Bounded search and external routing remain limitations.

**Recording cue:** Show slide 6. Use only the final retained twenty-pair result. Explain the feasibility/usefulness distinction; do not claim current-world success or a usefulness advantage.

**Sources:** evaluation/final_report.md; evaluation/final/summary.json; evaluation/PROTOCOL.md

## 7. Next steps — 3:40–4:10 · 30 seconds

Before submission, I will collect independent anonymous ratings of feasibility and usefulness, and use that feedback to improve pacing and preserve useful stops after disruptions. I will refine the recorded code walkthrough and add the remaining presentation material, including a concise rejection case. Finally, I will verify the public link and local setup, then package the source, README, resource citations, evaluation evidence and an accessible video link for submission.

**Recording cue:** Show slide 7. State future work honestly. Closure recovery, cloud hosting, difficult-case tests and the linked recording already exist; independent human review and final course submission remain pending. Finish at approximately 4:10.

**Sources:** https://github.com/onexi/ps06; deliverables/README.md; evaluation/final_report.md

## Evidence reference for questions

The final retained AI review contains twenty complete anonymous pairs. Planner feasibility/usefulness means are 4.80/3.30 and Claude 4.35/3.85 (/5); usefulness preferences are 2 Planner, 17 Claude, 1 tie. Score totals are 96/66 and 87/77, divided by twenty. The same-model judge, development-set design, specific meal-boundary example and style differences limit interpretation. Human completed pairs remain zero. Current project-checker diagnostics are 20/20 Planner and 12/20 Claude, with internal-policy and shared-helper caveats; they do not establish architectural superiority. The code has 102 passing offline tests and 9/9 synthetic fault cases, which do not establish live reliability. Sources: evaluation/final_report.md and evaluation/final/.
