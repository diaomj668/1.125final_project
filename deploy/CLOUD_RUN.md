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

Live URL: https://massachusetts-trip-planner-687668765244.us-east1.run.app/. Revision `massachusetts-trip-planner-00004-w5q` serves 100% of traffic using the pinned image digest in `evaluation/deployment.json`, built from runtime source commit `d5d70f7`. The existing service identity, Secret Manager references, private state storage and runtime limits were preserved.

Public checks confirmed that the homepage, terms and privacy pages match the runtime source byte for byte. A walking plan included required lunch and passed dataset checks. Simulating a future restaurant closure rebuilt a checked four-stop plan while retaining the completed first visit and its $15 estimated spending; the revised $80 total remained inside the original $120 estimated place budget. These checks use historical venue records and are not live venue verification. Claude form filling was verified on an earlier revision; this redeployment did not generate another Claude request.

The public Google frontend returns 404 for `/healthz`; external uptime checks should request `/`. Deployment and image provenance are separate from the offline AI comparison.
