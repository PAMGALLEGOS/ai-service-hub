# Reintenta SOLO el paso 7 (gcloud run deploy) con la imagen ya construida. No reconstruye ni crea infraestructura.
# Uso: powershell -ExecutionPolicy Bypass -File infrastructure\redeploy-step7.ps1
$ErrorActionPreference = "Stop"
$P = $env:ASH_GCP_PROJECT; if (-not $P) { throw "Define ASH_GCP_PROJECT con el ID de tu proyecto de Google Cloud." }; $R = "us-central1"; $SVC = "ai-service-hub"
$RUN_SA = "ash-runtime@$P.iam.gserviceaccount.com"
$MODEL = "gemini-3.5-flash"   # validado en el despliegue anterior
$IMAGE_PATH = "$R-docker.pkg.dev/$P/ash/app"

$GCLOUD = (Get-Command gcloud.cmd -ErrorAction SilentlyContinue).Source
if (-not $GCLOUD) { $GCLOUD = (Get-Command gcloud -ErrorAction Stop).Source }

Write-Host "`nBuscando la imagen más reciente en Artifact Registry..." -ForegroundColor Cyan
$ErrorActionPreference = "Continue"
$tag = & $GCLOUD artifacts docker images list $IMAGE_PATH --include-tags --sort-by="~UPDATE_TIME" --limit=1 --format="value(tags)" --project $P
$code = $LASTEXITCODE
$ErrorActionPreference = "Stop"
if ($code -ne 0 -or -not $tag) { throw "No encontré una imagen en $IMAGE_PATH. Avísame antes de reconstruir." }
$tag = ($tag -split ",")[0].Trim()
$IMAGE = "${IMAGE_PATH}:$tag"
Write-Host "  Imagen: $IMAGE"

$ok = Read-Host "¿Desplegar $SVC con esta imagen en $P ($R)? Escribe SI para continuar"
if ($ok -ne "SI") { Write-Host "Cancelado." -ForegroundColor Yellow; exit 0 }

$ErrorActionPreference = "Continue"
& $GCLOUD run deploy $SVC --image $IMAGE --project $P --region $R --service-account $RUN_SA `
  --allow-unauthenticated --memory 1Gi --cpu 1 --min-instances 0 --max-instances 1 --concurrency 40 --timeout 300 `
  "--set-env-vars=ENVIRONMENT=prod,LLM_PROVIDER=gemini,COOKIE_SECURE=true,GEMINI_MODEL=$MODEL" `
  "--set-secrets=GEMINI_API_KEY=ash-gemini-api-key:latest,DATABASE_URL=ash-database-url:latest,JWT_SECRET=ash-jwt-secret:latest"
$code = $LASTEXITCODE
$ErrorActionPreference = "Stop"
if ($code -ne 0) { throw "El despliegue falló (código $code). Revisa los logs de la revisión en Cloud Run." }

$url = & $GCLOUD run services describe $SVC --project $P --region $R --format="value(status.url)"
Write-Host "`nListo: $url" -ForegroundColor Green
Write-Host "Prueba: $url/api/v1/health"
