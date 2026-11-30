# Final presentation speaking outline

This outline accompanies the seven-slide **Massachusetts Trip Planner — Final Demonstration** saved in Spaces. Suggested pacing is approximately five to six minutes; this is a rehearsal suggestion, not an instructor-specified final duration.

## 1. Massachusetts Trip Planner

I built a Massachusetts itinerary planner that turns a trip request into a route that code can check. The project’s main contribution is the separation between generating a plan, checking constraints and recovering when the plan becomes invalid. Claude extracts parameters from natural language. Python chooses actual places from the historical catalog.

## 2. How the planner checks a trip

A trip request makes the budget, time window, interests and required meals explicit. The planner searches the catalog and the checker rechecks the proposed itinerary against records and constraints. A failed stop can be excluded before rebuilding. The checker shares some parsing, routing and cost helpers with the planner, which is why a separate check alone does not establish correctness or usefulness.

## 3. Recovery after a reported closure

In this demonstration, two visits including lunch are complete. Their estimated cost is $40, leaving $40 from the original $80 budget. I deliberately report the next planned stop, New England Aquarium, as closed. This is a simulated user report, not a claim about its actual availability. The checker flags unavailable, completed visits remain fixed, and the remaining itinerary changes to Boston Common and Cheers. The end time and transportation assumptions remain unchanged. If the search finds no checked continuation, it says so rather than silently relaxing constraints.

## 4. Matched evaluation design

I evaluated the original 20 requests under two information conditions using claude-sonnet-5-5. In the request-only condition, Claude has no venue catalog. In the controlled condition, both systems use the same shortlist, selected before either runs. Both use the same budget estimates, duration rules, day windows and offline driving assumptions. Raw model outputs, usage and latency are saved. There is one generation per request, so this experiment does not estimate response variability.

## 5. Recovery and rejection tests

The project passes 59 automated tests and nine separate synthetic disruption cases. These exercise closure recovery, late starts, impossible budget or required-meal timing, unreachable routes, service outages and rejection of a stale draft before rebuilding. Synthetic cases provide reproducible behavior evidence, not real-world success-rate estimates. Tests also pass in an isolated virtual environment and Docker Python 3.12.

## 6. Shared-catalog results

The planner generates checked itineraries for all 20 requests. With the same venue catalog, Claude also generates 20 itineraries, of which 12 pass the project checker. Flags include meal timing, assumed costs, recorded hours and budget. Some internal category/URL policies were not fully included in the prompt, so the report includes a post-hoc sensitivity check that leaves unlabeled snack/food interpretation unverified; that weaker check gives 15/20. The primary strict-check result remains 12/20, and five plans have unlabeled food stops needing independent interpretation. In the request-only condition, Claude declines all 20 requests because it lacks records. That is cautious behavior, not a hallucination finding or a controlled architectural win.

Passing constraints does not prove a trip is enjoyable or useful. Independent reviewers still need to rate anonymous A/B plans for feasibility and usefulness. The forms are ready, and no human scores are filled in.

## 7. Limits and remaining independent review

The catalog is from September 2021. Hours and closures may be stale. Prices are explicit estimates and exclude transport, parking, tax and tip. The search is bounded and does not guarantee an optimal route. A no-plan result is not proof that no feasible itinerary exists. I prioritized the closure workflow, difficult cases and evaluation over taste personalization and joint multi-day clustering, following the midpoint feedback.

Before submitting, independent reviewers should fill the provided forms, and I should update the final report with their actual scores. The public URL remains temporary, so the repository also provides Docker and a no-key synthetic fallback.
