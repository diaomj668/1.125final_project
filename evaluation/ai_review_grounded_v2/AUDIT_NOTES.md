# AI review limitations observed during collection

These notes are a project-side spot check, separate from the external AI ratings. They do not change any AI score or count as human ratings. This is not an exhaustive validation of the judge.

## Case 01: overconfident meal-window assessment

The judge gave anonymous A feasibility 5 and said its Breakfast label fitted the window because it started at 10:06. The visit ends at 11:06, after the stated breakfast-window end of 10:30. Under the project's full-meal-within-window interpretation, the judge missed the end-time conflict. Its own explanation exposes the mistake. The raw score is retained; it should not be described as verified feasibility.

The frozen request states meal windows but does not spell out every internal meal/category policy. This wording limitation and the judge's start-only interpretation must both be disclosed; do not retrofit the input or rescore until the expected winner appears.

## Setup failure

The earlier directory ai_review_grounded preserves one technically truncated response at the initial 2,200-token limit. No complete rating existed. The new run uniformly allows 6,000 tokens for every pair, with the same judging instructions. The failed response and its token usage remain available for audit.

## Independence

The external judge sees anonymous A/B packets and the entire frozen shortlist, not the private identity mapping or project checker verdicts. It uses the same model ID as the baseline, claude-sonnet-5-5. Separate API calls are independent executions, but not independent human assessments or an independent model family. Shared model biases, prompt choices, historical records and A/B-note differences can affect scores.

The packets remove system labels but cannot guarantee the judge cannot infer authorship from writing style. Baseline packets retain their explanatory notes while planner packets have no equivalent notes; this presentation asymmetry can affect ratings. It is a limitation, not proof that it caused the observed preference.
