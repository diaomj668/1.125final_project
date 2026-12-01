# Hard cases on the real catalog

Real metadata (Sep 2021 snapshot), simulated disruptions, straight-line travel estimates, no live APIs. Expected outcomes are fixed before running. No live closure was observed or verified.

| Case | Expected | Actual | Passed |
|---|---|---|---|
| real_closure_replan | replanned without the closed place | replanned | True |
| impossible_budget | no checked plan | no_checked_plan | True |
| breakfast_after_window | no checked plan | no_checked_plan | True |
| sparse_area_fewer_stops | fewer than four stops or none, with no violations | no_checked_plan | True |

Full stops, checker findings and attempts are in hard_cases.json.
A no-plan result means the bounded search found no checked plan; it is not proof that none exists.
