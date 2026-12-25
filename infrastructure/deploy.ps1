# Despliegue de AI Service Hub en Cloud Run (Windows PowerShell 5.1+). Ejecutar desde la carpeta del proyecto:
#   powershell -ExecutionPolicy Bypass -File infrastructure\deploy.ps1
# Proyecto fijo y explícito: nunca usa el proyecto por defecto de gcloud.
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$P = $env:ASH_GCP_PROJECT; if (-not $P) { throw "Define ASH_GCP_PROJECT con el ID de tu proyecto de Google Cloud." }
$R    = "us-central1"
$SVC  = "ai-service-hub"
$REPO = "ash"
$RUN_SA   = "ash-runtime@$P.iam.gserviceaccount.com"   # identidad de Cloud Run: solo lee 3 secretos
$BUILD_SA = "ash-build@$P.iam.gserviceaccount.com"     # identidad de Cloud Build: construye y publica la imagen
$MODELS   = @("gemini-3.5-flash", "gemini-2.5-flash")  # se usa el primero disponible para tu API key

# Usa gcloud.cmd (no el envoltorio gcloud.ps1): así PowerShell 5.1 no convierte el stderr de gcloud en error terminante.
$GCLOUD = (Get-Command gcloud.cmd -ErrorAction SilentlyContinue).Source
if (-not $GCLOUD) { $GCLOUD = (Get-Command gcloud -ErrorAction Stop).Source }

function Invoke-Gcloud {
  # Ejecuta gcloud y detiene el script si el código de salida no es 0 (función simple: pasa --flags tal cual).
  # stderr va directo a la consola (progreso de gcloud); el éxito o fallo se decide solo por $LASTEXITCODE.
  $ErrorActionPreference = "Continue"   # solo dentro de esta función
  & $GCLOUD @args
  if ($LASTEXITCODE -ne 0) { throw "Falló: gcloud $($args[0]) $($args[1]) (código $LASTEXITCODE)" }
}

function Test-GcloudExists {
  # Devuelve $true si el recurso existe y $false si gcloud responde NOT_FOUND.
  # Cualquier otro error (permisos, autenticación, API deshabilitada, red) detiene el script con un mensaje claro.
  param([string[]] $GArgs)
  $ErrorActionPreference = "Continue"   # el stderr de gcloud no debe ser terminante aquí
  $out = & $GCLOUD @GArgs 2>&1 | ForEach-Object { "$_" }
  $code = $LASTEXITCODE
  if ($code -eq 0) { return $true }
  $text = ($out -join "`n")
  $what = "gcloud " + ($GArgs[0..2] -join " ")
  # Primero se descartan permisos y autenticación: un PERMISSION_DENIED puede decir "or it may not exist".
  if ($text -match "PERMISSION_DENIED|403|does not have permission") {
    throw "Permisos insuficientes en ${what}: tu cuenta no tiene acceso en el proyecto $P. Detalle: $($text.Trim())"
  }
  if ($text -match "UNAUTHENTICATED|401|reauthenticat|login|credentials") {
    throw "Autenticación en ${what}: ejecuta 'gcloud auth login' y vuelve a intentar. Detalle: $($text.Trim())"
  }
  if ($text -match "SERVICE_DISABLED|has not been used|is disabled") {
    throw "API deshabilitada en ${what}. Detalle: $($text.Trim())"
  }
  if ($text -match "NOT_FOUND|was not found|not found|does not exist") { return $false }
  throw "Error inesperado en $what (código $code). Detalle: $($text.Trim())"
}

function Read-SecretPlain([string] $prompt) {
  $sec = Read-Host -AsSecureString $prompt
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
  try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }   # libera y limpia la memoria BSTR
}

function Clean-Secret([string] $value) {
  if ($null -eq $value) { return "" }
  # Quita espacios, tabs, saltos de línea, BOM y espacios de ancho cero al inicio y al final.
  return ($value -replace '^[\s\uFEFF\u200B-\u200D\u00A0]+|[\s\uFEFF\u200B-\u200D\u00A0]+$', '').Trim()
}

function Get-GeminiError($err, [string] $key) {
  $code = 0; $body = ""
  $resp = $err.Exception.Response
  if ($resp) { try { $code = [int]$resp.StatusCode } catch { } }
  if ($err.ErrorDetails -and $err.ErrorDetails.Message) {
    $body = $err.ErrorDetails.Message                       # PowerShell 7
  } elseif ($resp -and ($resp | Get-Member -Name GetResponseStream)) {
    try {                                                   # Windows PowerShell 5.1
      $reader = New-Object IO.StreamReader($resp.GetResponseStream())
      try { $body = $reader.ReadToEnd() } finally { $reader.Dispose() }
    } catch { }
  }
  $status = ""; $reason = ""; $msg = $err.Exception.Message
  try {
    $j = $body | ConvertFrom-Json
    if ($j.error.status)  { $status = [string]$j.error.status }
    if ($j.error.message) { $msg = [string]$j.error.message }
    $reason = ($j.error.details | Where-Object { $_.reason } | Select-Object -First 1).reason
  } catch { }
  # Nunca mostrar la key: se enmascara si el mensaje la incluyera.
  if ($null -eq $msg) { $msg = "" }
  if ($body -and -not $status -and $msg -eq $err.Exception.Message) { $msg = "$msg | " + ($body.Substring(0, [Math]::Min(200, $body.Length))) }
  if ($key) { $msg = $msg.Replace($key, "***") }
  $msg = $msg -replace 'AIza[0-9A-Za-z_\-]{20,}', '***'

  $cat = "Error desconocido"; $hint = "Revisa el detalle y vuelve a intentar."
  if ($code -eq 0) {
    $cat = "Error de red"; $hint = "No hubo respuesta HTTP. Revisa tu conexión, VPN o proxy."
  } elseif ($code -eq 401 -or $reason -eq "API_KEY_INVALID" -or $msg -match "API key not valid") {
    $cat = "Autenticación"; $hint = "La API key no es válida. Genera o copia de nuevo la key en AI Studio."
  } elseif ($code -eq 403) {
    $cat = "Permisos"; $hint = "La key existe pero no tiene acceso: revisa restricciones de la key (API/IP/referrer) o que Generative Language API esté habilitada en su proyecto."
  } elseif ($code -eq 404) {
    $cat = "Modelo inexistente"; $hint = "Ese modelo no está disponible para tu key."
  } elseif ($code -eq 429) {
    $cat = "Cuota"; $hint = "Se alcanzó la cuota o el límite de gasto. Revisa límites y facturación en AI Studio."
  } elseif ($code -eq 400) {
    $cat = "Solicitud inválida"; $hint = "Google rechazó la solicitud. Revisa el detalle."
  }
  $detail = (@($status, $reason, $msg) | Where-Object { $_ }) -join " - "
  return [pscustomobject]@{ Code = $code; Category = $cat; Detail = $detail; Hint = $hint }
}

function Set-Secret([string] $name, [string] $value) {
  if ([string]::IsNullOrWhiteSpace($value)) { throw "El valor de $name está vacío." }
  $tmp = [IO.Path]::GetTempFileName()
  try {
    [IO.File]::WriteAllText($tmp, $value)   # sin salto de línea final
    if (Test-GcloudExists @("secrets", "describe", $name, "--project", $P)) {
      Invoke-Gcloud secrets versions add $name "--data-file=$tmp" --project $P
    } else {
      Invoke-Gcloud secrets create $name "--data-file=$tmp" --replication-policy=automatic --project $P
    }
  } finally {
    if (Test-Path $tmp) { Remove-Item $tmp -Force }   # se borra aunque gcloud falle
  }
}

function Ensure-ServiceAccount([string] $email, [string] $display) {
  $id = $email.Split("@")[0]
  if (-not (Test-GcloudExists @("iam", "service-accounts", "describe", $email, "--project", $P))) {
    Invoke-Gcloud iam service-accounts create $id --display-name $display --project $P
  }
}

# ---------- 1. APIs ----------
Write-Host "`n[1/7] Habilitando APIs: Cloud Run, Cloud Build, Artifact Registry, Secret Manager, IAM..." -ForegroundColor Cyan
Invoke-Gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com iam.googleapis.com --project $P

# ---------- 2. Credenciales y validación de Gemini ----------
Write-Host "`n[2/7] Credenciales (se escriben ocultas; no quedan en pantalla, historial ni repositorio)" -ForegroundColor Cyan
$gemini = Clean-Secret (Read-SecretPlain "API key de Gemini")
$dburl  = Clean-Secret (Read-SecretPlain "URI de Supabase (Transaction pooler, con contraseña)")

if ([string]::IsNullOrEmpty($gemini)) { throw "La API key de Gemini está vacía." }
if ($gemini -match '\s') { throw "La API key contiene espacios o saltos de línea internos. Cópiala de nuevo desde AI Studio." }
if ($gemini -notmatch '^[A-Za-z0-9_\-\.]+$') { throw "La API key contiene caracteres no válidos (posible carácter invisible al pegar). Cópiala de nuevo." }
Write-Host ("  API key leída: {0} caracteres (no se muestra)." -f $gemini.Length)

if ($dburl -match '\s') { throw "La URI de Supabase contiene espacios internos. Revisa que la contraseña no tenga espacios sin codificar." }
if ($dburl -notmatch "^postgres(ql)?://") { throw "La URI de Supabase debe iniciar con postgresql://" }

$model = $null
foreach ($m in $MODELS) {
  try {
    Invoke-RestMethod -Method Get -Uri "https://generativelanguage.googleapis.com/v1beta/models/$m" -Headers @{ "x-goog-api-key" = $gemini } | Out-Null
    $model = $m; break
  } catch {
    $info = Get-GeminiError $_ $gemini
    Write-Host ("  Modelo {0}: HTTP {1} | {2} | {3}" -f $m, $info.Code, $info.Category, $info.Detail) -ForegroundColor Yellow
    # Autenticación, permisos o cuota afectan a todos los modelos: no tiene caso probar el siguiente.
    if ($info.Category -ne "Modelo inexistente") {
      throw ("Validación de Gemini detenida: {0}. {1}" -f $info.Category, $info.Hint)
    }
  }
}
if (-not $model) { throw "Ningún modelo de la lista existe para tu API key. Revisa los modelos disponibles en AI Studio." }
Write-Host "  Modelo confirmado: $model" -ForegroundColor Green

# JWT_SECRET con generador criptográficamente seguro (48 bytes -> base64)
$bytes = New-Object byte[] 48
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
$jwt = [Convert]::ToBase64String($bytes)

Write-Host "`n[3/7] Guardando secretos en Secret Manager..." -ForegroundColor Cyan
try {
  Set-Secret "ash-gemini-api-key" $gemini
  Set-Secret "ash-database-url" $dburl
  if (-not (Test-GcloudExists @("secrets", "describe", "ash-jwt-secret", "--project", $P))) { Set-Secret "ash-jwt-secret" $jwt }
} finally {
  $gemini = $null; $dburl = $null; $jwt = $null; [GC]::Collect()
}

# ---------- 4. Cuentas de servicio con permisos mínimos ----------
Write-Host "`n[4/7] Cuentas de servicio dedicadas..." -ForegroundColor Cyan
Ensure-ServiceAccount $RUN_SA "AI Service Hub runtime"
Ensure-ServiceAccount $BUILD_SA "AI Service Hub build"
Start-Sleep -Seconds 10   # propagación de IAM
foreach ($s in "ash-gemini-api-key", "ash-database-url", "ash-jwt-secret") {
  # Runtime: lectura SOLO de estos 3 secretos (no a nivel proyecto)
  Invoke-Gcloud secrets add-iam-policy-binding $s "--member=serviceAccount:$RUN_SA" --role=roles/secretmanager.secretAccessor --project $P --quiet | Out-Null
}
foreach ($role in "roles/logging.logWriter", "roles/artifactregistry.writer", "roles/storage.admin") {
  # Build: escribir logs, publicar la imagen y usar su bucket regional de código fuente
  Invoke-Gcloud projects add-iam-policy-binding $P "--member=serviceAccount:$BUILD_SA" "--role=$role" --condition=None --quiet | Out-Null
}

# ---------- 5. Repositorio de imágenes ----------
Write-Host "`n[5/7] Artifact Registry..." -ForegroundColor Cyan
if (-not (Test-GcloudExists @("artifacts", "repositories", "describe", $REPO, "--location", $R, "--project", $P))) {
  Invoke-Gcloud artifacts repositories create $REPO --repository-format=docker --location $R --project $P
}

# ---------- 6. Build (Dockerfile raíz: frontend + backend en una imagen) ----------
$TAG = Get-Date -Format "yyyyMMdd-HHmmss"
$IMAGE = "$R-docker.pkg.dev/$P/$REPO/app:$TAG"
Write-Host "`n[6/7] Construyendo imagen $IMAGE (4 a 7 min)..." -ForegroundColor Cyan
Invoke-Gcloud builds submit --tag $IMAGE --project $P --region $R `
  "--service-account=projects/$P/serviceAccounts/$BUILD_SA" --default-buckets-behavior=regional-user-owned-bucket

# ---------- 7. Despliegue ----------
Write-Host "`n[7/7] Desplegando en Cloud Run..." -ForegroundColor Cyan
Invoke-Gcloud run deploy $SVC --image $IMAGE --project $P --region $R --service-account $RUN_SA `
  --allow-unauthenticated --memory 1Gi --cpu 1 --min-instances 0 --max-instances 1 --concurrency 40 --timeout 300 `
  "--set-env-vars=ENVIRONMENT=prod,LLM_PROVIDER=gemini,COOKIE_SECURE=true,GEMINI_MODEL=$model" `
  "--set-secrets=GEMINI_API_KEY=ash-gemini-api-key:latest,DATABASE_URL=ash-database-url:latest,JWT_SECRET=ash-jwt-secret:latest"

$url = & $GCLOUD run services describe $SVC --project $P --region $R --format="value(status.url)"
Write-Host "`nListo: $url" -ForegroundColor Green
Write-Host "Prueba: $url/api/v1/health"
