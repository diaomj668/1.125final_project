# Cloud Run deployment

Target project: `ma-trip-planner-md-2026`. Region: `us-east1`.

`Dockerfile.cloud` packages the evaluated 2021 metadata with the app. The public repository does not contain that large data file. `prepare_cloud.sh` downloads it directly from the original UCSD source and checks its SHA-256 against the frozen evaluation manifest before building an AMD64 image.

Preparation:

```bash
bash deploy/prepare_cloud.sh
```

This enables the needed APIs, creates a private Artifact Registry repository if absent, uses managed Cloud Build to build and push the image (set `BUILD_MODE=local` to build with Docker in the current shell). It does not upload any existing API keys or publish a public service. The resulting `cloud-deployment-plan.json` records the exact image and proposed resource limits.

Cloud configuration:

- Listen on `0.0.0.0` and the injected `PORT`; `/healthz` reports readiness after metadata loading.
- Set `GCS_SESSION_BUCKET` to a private bucket available to the runtime service identity. Snapshots preserve the actual server-side itinerary, completed prefix and request constraints for two hours across restarts/instances.
- Snapshots use JSON with an explicit type allowlist and catalog record IDs, not pickle or client-supplied executable data.
- The daily Claude call counter uses Cloud Storage generation preconditions so restarts/concurrent instances cannot reset or overwrite it. Storage failures reject chat rather than bypassing the cap.
- Keep the state bucket private. Give only the dedicated runtime identity the necessary object access. A one-day bucket lifecycle can remove expired snapshot/quota objects; the app enforces the shorter two-hour snapshot expiry.
- Store existing Anthropic and Google API keys as Secret Manager versions. Grant the runtime identity access only to the named secrets. Do not put them in source, Docker image layers or shell command arguments.
- Proposed limits: one vCPU, 1 GiB RAM, maximum one instance, zero minimum instances, concurrency four and 20 chat calls per UTC day. Cloud charges still depend on usage; these settings are not a guaranteed dollar cap.
- Configure the Maps JavaScript key for the resulting Cloud Run hostname. Catalog map fallback remains available if Google display authorization fails.

Before public deployment, review the resource plan and explicitly authorize secret migration, runtime access and anonymous website access. The existing local/tunnel deployment remains available throughout preparation.

## Verified deployment

Live URL: https://massachusetts-trip-planner-687668765244.us-east1.run.app/. Revision `massachusetts-trip-planner-00002-2d5` uses the pinned image digest recorded in `evaluation/deployment.json`. The isolated managed container readiness build passed; the public homepage, actual Claude form filling, saved plans and closure recovery were verified. The public Google frontend returns 404 for `/healthz`; the container readiness probe succeeds internally, and external uptime checks should request `/`.

The Maps display key is not authorized for the new hostname, so the interface uses the existing OpenStreetMap catalog fallback. Google Routes calculations and Google Maps navigation links remain available.

Recovery now explores up to two additional checked continuations excluding newly introduced restaurant choices when the first replacement shortens the day. It prefers retained original visits, then total visits, then lower estimated cost; no limits are relaxed and this remains a bounded search. The public Border Cafe scenario produced four stops for $67. The interface shows discarded original visits and search notes. Meal controls show 60-minute windows and flag time conflicts before planning.
