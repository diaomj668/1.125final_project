# Code and content review — November 30, 2026

Scope: planner/checker/recovery, HTTP and cloud state, browser interface, configuration and deployment helpers, evaluation/reviewer scripts, documentation, tracked credentials and commit attribution. The retained final evaluation has twenty complete actual AI judgments; scoring arithmetic and raw-response integrity are verified.

## Corrections

- Public AI report regeneration now derives A/B identities from exact matches between frozen anonymous text and the published named outputs, without reading or publishing the private human-review key. Changed or ambiguous source matches are rejected.
- Local temporary-tunnel deployment writes its own receipt and preserves the Cloud Run deployment evidence.

- Local Google-key helpers now preserve the existing Compose project and external metadata mount, preserve the other configured keys, and support form-only deployments without a Claude key. They refuse to recreate an unidentified service.
- CLI inputs reject nonfinite/negative budgets, invalid times or coordinates, reversed day windows and invalid stop/radius limits before loading data or calling services. Interests are deduplicated.
- A required-meal time conflict clears the previous itinerary and pass badge rather than leaving a stale successful result on screen.
- Leaflet tooltips escape external place names and geocoded labels.
- Privacy documentation describes Cloud Run hosting, two-hour private snapshots, asynchronous one-day lifecycle cleanup, persistent usage counters, OSRM fallback and the intentionally public browser display key. Local deployment instructions are distinguished from Cloud Run.
- Reviewer HTML now includes full disclosed constraints and the shared historical catalog when available. Identity keys and scores remain excluded from anonymous bundles. Existing model inputs and judgments remain frozen.
- The chat instructions explicitly leave required meals empty when the user only requests a food interest.
- Current project documentation and presentation notes use project-owner attribution. No artificial collaborator trailers or credential literals were found in the scanned commit history.

## Verification

102 offline regression and saved-evidence tests pass, including new configuration, CLI and reviewer-evidence regressions. Nine synthetic recovery scenarios and four controlled real-catalog hard cases pass. The real-catalog closures are simulated, not observed live closures. Python compilation and deployment-shell syntax checks pass. Browser validation confirms that an invalid required meal no longer shows the prior pass badge or itinerary. Credential-pattern checks cover tracked text and history without printing secrets.

## Remaining limits

- This is a bounded greedy search with up to two additional restaurant-exclusion recovery alternatives, not a globally optimal route or usefulness guarantee.
- The historical September 2021 hours and price-tier assumptions do not establish current availability or actual spending.
- The final same-model AI review is exploratory, includes a specific boundary example, and is not independent human validation. Human score sheets remain blank. See evaluation/final_report.md.
- Google map display authorization for the Cloud Run hostname is still absent; the documented OpenStreetMap catalog fallback works. Google Routes and external Google directions remain available.
- The persistent Claude cap limits requests, not dollars. Routes have no persistent global daily cap. Per-client limits are in memory and rely on forwarded client addresses, so they are not a robust anti-abuse boundary. The public demo is not a hardened production service.
- Native Cloud Run lifecycle cleanup is asynchronous; a two-hour session expiry is not a promise of immediate physical deletion.

This review finds and fixes specific defects; passing tests does not establish the absence of other defects.

The evaluated source and final report are published on GitHub. Cloud Run revision `massachusetts-trip-planner-00005-cf4` serves the runtime source from commit `dcafb42`; the pinned image and public verification are recorded in evaluation/deployment.json. Public planning and simulated closure recovery passed smoke checks; these checks do not establish real-world venue availability.
