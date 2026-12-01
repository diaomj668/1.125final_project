# Deployment options

The primary public demo runs on Google Cloud Run independently of a local computer. See [Cloud Run deployment](deploy/CLOUD_RUN.md) for the current image, private state storage, Secret Manager and persistent daily chat quota. The instructions below describe the optional **local Docker / temporary tunnel fallback** only.

# Docker deployment

Requirements: Docker Desktop and Python 3.10+. Run commands from this checkout. Data is mounted read-only and is not baked into the image or committed to Git.

## First launch

1. Obtain the Massachusetts metadata file from the UCSD Google Local source linked in README and place `meta-Massachusetts.json.gz` inside `data/raw/`.
2. Run `bash start-docker.command`. The optional service keys use hidden prompts. Form planning works without Claude; transit needs the configured Google Routes service.
3. Open http://127.0.0.1:8000. The tunnel log prints the temporary public URL.

For an external dataset directory, set `PLANNER_DATA_DIR` to that directory before running the launcher. It must contain `meta-Massachusetts.json.gz`. The default is `./data/raw`.

## Update the existing demo

The deployment helper reuses an explicitly named existing planner container's service settings in memory, builds this checkout, updates the running services and verifies the new public page. It refreshes an existing temporary-tunnel README URL and writes a non-secret receipt to `evaluation/local_deployment.json`. The primary Cloud Run record at `evaluation/deployment.json` is preserved.

```bash
python3 scripts/deploy_local.py --data ../data/raw --reuse-container mit125-trip-planner-planner-1
```

For another machine with metadata in the default directory and service credentials already set securely in the shell:

```bash
python3 scripts/deploy_local.py --data data/raw
```

The Compose project name is `mit125-trip-planner` when using this helper. Stop its services with:

```bash
docker compose -p mit125-trip-planner --profile share down
```

No API key is needed to stop the services. Docker Desktop must stay running. The temporary Cloudflare hostname may change if the tunnel is recreated. Local form-based and synthetic demos provide a fallback but do not make the public URL permanent.

## Service configuration

The backend Routes key must allow Routes API. The separate website-restricted map display key must allow Maps JavaScript API for the exact public hostname and `http://localhost:8000/*` / `http://127.0.0.1:8000/*` as appropriate. The display key is public by design. Routes and Anthropic keys stay server-side.

`configure-google.py` and `configure-map.py` update existing container settings without intentionally writing credentials to files. Run them from this checkout after deployment. Docker administrators can inspect container environment variables.

For a manual launch, securely set `ANTHROPIC_API_KEY`, `GOOGLE_MAPS_API_KEY`, `GOOGLE_MAPS_BROWSER_KEY`, and optionally `PLANNER_DATA_DIR`, then run:

```bash
docker compose -p mit125-trip-planner --profile share up -d --build
```

Limits: Compose sets 50 chat calls per UTC day and 10 chat calls per IP per hour. Counters reset on restart. Routes calls have no persistent global daily budget. The Python development HTTP server and temporary tunnel remain demonstration infrastructure. Cloud Run provides stable demonstration hosting and a persistent Claude call cap. Comprehensive Routes spending controls and production hardening remain deferred.
