# Synthetic disruption evaluation

Fictional venues, deterministic distance estimates and explicit fault injection. These results are regression evidence, not a real-world feasibility or chatbot comparison.

| Scenario | Expected behavior | Passed |
|---|---|---|
| closure_after_completed_lunch | replanned | True |
| late_start | replanned | True |
| all_venues_reported_unavailable | no_checked_plan | True |
| late_start_misses_required_lunch | no_checked_plan | True |
| insufficient_budget | no_checked_plan | True |
| meal_time_conflict | no_checked_plan | True |
| unreachable_routes | no_checked_plan | True |
| route_service_outage | explicit_service_error | True |
| stale_draft_check_reject_rebuild | checked_rebuild | True |

Full before/after stops, checker findings and attempts are saved in recovery.json.
No checked plan means the bounded search found no checked solution; it is not a proof of infeasibility.
