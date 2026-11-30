#!/usr/bin/env bash
# Run only after reviewing the prepared plan and authorizing public runtime access.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" != "--apply-approved-plan" ]; then
  echo 'Review cloud-deployment-plan.json and authorize secret migration, runtime access and public access first.' >&2
  exit 2
fi
PROJECT_ID="${PROJECT_ID:-ma-trip-planner-md-2026}"
REGION="${REGION:-us-east1}"
SERVICE=massachusetts-trip-planner
RUNTIME="planner-runtime@$PROJECT_ID.iam.gserviceaccount.com"
BUCKET="$PROJECT_ID-state"
IMAGE="$(python3 -c 'import json; print(json.load(open("cloud-deployment-plan.json"))["image"])')"
for secret in planner-anthropic planner-google-routes planner-google-browser; do
  gcloud secrets versions describe latest --secret="$secret" --project="$PROJECT_ID" >/dev/null
 done
if ! gcloud iam service-accounts describe "$RUNTIME" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud iam service-accounts create planner-runtime --display-name='Trip planner runtime' --project="$PROJECT_ID" --quiet
fi
if ! gcloud storage buckets describe "gs://$BUCKET" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud storage buckets create "gs://$BUCKET" --location="$REGION" --uniform-bucket-level-access --public-access-prevention --project="$PROJECT_ID" --quiet
fi
LIFECYCLE="$(mktemp)"
trap 'rm -f "$LIFECYCLE"' EXIT
printf '%s\n' '{"rule":[{"action":{"type":"Delete"},"condition":{"age":1}}]}' > "$LIFECYCLE"
gcloud storage buckets update "gs://$BUCKET" --lifecycle-file="$LIFECYCLE" --quiet
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member="serviceAccount:$RUNTIME" --role=roles/storage.objectUser --quiet
for secret in planner-anthropic planner-google-routes planner-google-browser; do
  gcloud secrets add-iam-policy-binding "$secret" --member="serviceAccount:$RUNTIME" --role=roles/secretmanager.secretAccessor --project="$PROJECT_ID" --quiet
done
gcloud run deploy "$SERVICE" --image="$IMAGE" --project="$PROJECT_ID" --region="$REGION" --service-account="$RUNTIME" --cpu=1 --memory=1Gi --min=0 --max=1 --concurrency=4 --port=8080 --timeout=120 --set-env-vars="GCS_SESSION_BUCKET=$BUCKET,CHAT_DAILY_CAP=20,ANTHROPIC_MODEL=claude-sonnet-5-5" --set-secrets='ANTHROPIC_API_KEY=planner-anthropic:latest,GOOGLE_MAPS_API_KEY=planner-google-routes:latest,GOOGLE_MAPS_BROWSER_KEY=planner-google-browser:latest' --allow-unauthenticated --quiet
gcloud run services describe "$SERVICE" --project="$PROJECT_ID" --region="$REGION" --format='value(status.url)'
