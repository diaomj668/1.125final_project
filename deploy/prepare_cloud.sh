#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PROJECT_ID="${PROJECT_ID:-ma-trip-planner-md-2026}"
REGION="${REGION:-us-east1}"
REPOSITORY="trip-planner"
IMAGE="$REGION-docker.pkg.dev/$PROJECT_ID/$REPOSITORY/planner:$(git rev-parse --short HEAD)"
gcloud services enable run.googleapis.com artifactregistry.googleapis.com iam.googleapis.com secretmanager.googleapis.com storage.googleapis.com --project="$PROJECT_ID" --quiet
if ! gcloud artifacts repositories describe "$REPOSITORY" --location="$REGION" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud artifacts repositories create "$REPOSITORY" --repository-format=docker --location="$REGION" --project="$PROJECT_ID" --quiet
fi
mkdir -p data/raw
if [ ! -f data/raw/meta-Massachusetts.json.gz ]; then
  curl --fail --location --retry 2 https://mcauleylab.ucsd.edu/public_datasets/gdrive/googlelocal/meta-Massachusetts.json.gz --output data/raw/meta-Massachusetts.json.gz
fi
python3 - <<'PY'
from pathlib import Path
import hashlib,json
expected=json.loads(Path('evaluation/benchmark/grounded/manifest.json').read_text())['data_sha256']
actual=hashlib.sha256(Path('data/raw/meta-Massachusetts.json.gz').read_bytes()).hexdigest()
if actual!=expected: raise SystemExit('Dataset checksum differs from the evaluated dataset. Deployment stopped.')
print('Dataset checksum verified.')
PY
if [ "${BUILD_MODE:-managed}" = "local" ]; then
  gcloud auth configure-docker "$REGION-docker.pkg.dev" --quiet
  docker build --platform linux/amd64 -f deploy/Dockerfile.cloud -t "$IMAGE" .
  docker push "$IMAGE"
else
  gcloud services enable cloudbuild.googleapis.com --project="$PROJECT_ID" --quiet
  gcloud builds submit --config=deploy/cloudbuild.yaml --substitutions="_IMAGE=$IMAGE" --project="$PROJECT_ID" --quiet .
fi
python3 - "$PROJECT_ID" "$REGION" "$IMAGE" <<'PY'
from pathlib import Path
import json,sys
plan={'project':sys.argv[1],'region':sys.argv[2],'image':sys.argv[3],
      'service':'massachusetts-trip-planner','cpu':1,'memory':'1Gi','max_instances':1,
      'min_instances':0,'concurrency':4,'chat_daily_cap':20,
      'state_bucket':sys.argv[1]+'-state','state_expiration_seconds':7200,
      'status':'Image prepared; runtime secret grants and public deployment not yet applied'}
Path('cloud-deployment-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
print(json.dumps(plan,indent=2))
PY
