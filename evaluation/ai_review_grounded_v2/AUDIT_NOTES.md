# Current AI review method and limits

The judge checks each labelled meal’s start AND end against the full meal window. It scores constraint feasibility separately from optional-stop count, idle gaps and usefulness, and is instructed not to reward explanatory prose length.

The instructions contain the 10:06–11:06 breakfast example, derived from a known judging error in case 01. No system identity or target score is supplied, but the example teaches an interpretation on a known test case. This is exploratory AI assessment, not an untouched held-out evaluation of judge accuracy. It does not establish real-world feasibility or human agreement.

Both A/B packets and their entire historical catalog shortlist are supplied. Labels are anonymous, but writing style may reveal authorship. Baseline packets include more explanatory notes than planner packets. The judge and baseline use the same model ID; correlated bias is possible.

Pair 10 returned an unescaped quoted word in a rationale. Only JSON escaping was repaired. response.json, error.json and format_repair.json preserve the evidence. No score or explanation content was changed and no replacement API judgment was requested. All twenty raw responses match the saved ratings after that one documented escaping repair. Input hashes, A/B mappings, totals and means have been checked. Human score sheets remain blank and untouched.
