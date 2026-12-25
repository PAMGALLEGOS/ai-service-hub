# Actualiza SOLO el secreto ash-database-url, después de validar la conexión a Supabase.
# Uso (desde la carpeta del proyecto):
#   Solo validar, sin cambiar nada en GCP:  powershell -ExecutionPolicy Bypass -File infrastructure\update-db-secret.ps1 -CheckOnly
#   Validar y luego actualizar el secreto:  powershell -ExecutionPolicy Bypass -File infrastructure\update-db-secret.ps1
# La URI se arma aquí: la contraseña se codifica para URL, así los caracteres especiales (@ # % / ? : etc.) no rompen la URI.
param([switch] $CheckOnly)
$ErrorActionPreference = "Stop"
$P = $env:ASH_GCP_PROJECT; if (-not $P) { throw "Define ASH_GCP_PROJECT con el ID de tu proyecto de Google Cloud." }
$SECRET = "ash-database-url"

$GCLOUD = (Get-Command gcloud.cmd -ErrorAction SilentlyContinue).Source
if (-not $GCLOUD) { $GCLOUD = (Get-Command gcloud -ErrorAction Stop).Source }

function Read-SecretPlain([string] $prompt) {
  $sec = Read-Host -AsSecureString $prompt
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
  try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}
function Clean-Secret([string] $value) {
  if ($null -eq $value) { return "" }
  return ($value -replace '^[\s\uFEFF\u200B-\u200D\u00A0]+|[\s\uFEFF\u200B-\u200D\u00A0]+$', '').Trim()
}

# ---------- 1. Datos de conexión ----------
Write-Host "`n[1/4] Datos de conexión (entrada oculta)" -ForegroundColor Cyan
Write-Host "  En Supabase: Connect > Transaction pooler. Copia la URI tal cual, con el texto [YOUR-PASSWORD]."
$template = Clean-Secret (Read-SecretPlain "URI del Transaction pooler (con [YOUR-PASSWORD])")
$dbPass      = Read-SecretPlain "Contraseña de la base de datos (sin corchetes)"
if ($dbPass -ne (Clean-Secret $dbPass)) { Write-Host "  Aviso: se quitaron espacios al inicio/final de la contraseña." -ForegroundColor Yellow; $dbPass = Clean-Secret $dbPass }
if ([string]::IsNullOrEmpty($dbPass)) { throw "La contraseña está vacía." }
if ($dbPass -match '^\[.*\]$') { throw "La contraseña está entre corchetes [ ]. Escríbela sin corchetes." }

$m = [regex]::Match($template, '^postgres(?:ql)?://([^:@/\s]+)(?::[^@\s]*)?@([^:/?\s]+):(\d+)/([^?\s]+)(\?\S*)?$')
if (-not $m.Success) { throw "La URI no tiene el formato postgresql://usuario:[YOUR-PASSWORD]@host:puerto/base" }
$user = $m.Groups[1].Value; $hostName = $m.Groups[2].Value; $port = $m.Groups[3].Value; $db = $m.Groups[4].Value
Write-Host "  Usuario: $user | Host: $hostName | Puerto: $port | BD: $db"

if ($hostName -like "db.*.supabase.co") { throw "Esa es la conexión directa (solo IPv6; Cloud Run no la alcanza). Usa la URI del Transaction pooler (host *.pooler.supabase.com)." }
if ($hostName -notlike "*.pooler.supabase.com") { Write-Host "  Aviso: el host no es *.pooler.supabase.com." -ForegroundColor Yellow }
if ($user -notmatch '^postgres\.[a-z0-9]+$') { throw "El usuario del pooler debe ser postgres.<id-del-proyecto> (ejemplo: postgres.abcdxyz). Recibido: $user" }
if ($port -ne "6543") { Write-Host "  Aviso: el Transaction pooler usa el puerto 6543 (recibido $port)." -ForegroundColor Yellow }

$enc = [Uri]::EscapeDataString($dbPass)
if ($enc -ne $dbPass) { Write-Host "  La contraseña tiene caracteres especiales: se codificaron para la URI." }
$dburl = "postgresql://${user}:${enc}@${hostName}:${port}/${db}?sslmode=require"
$dbPass = $null; $enc = $null

# ---------- 2. Validación local con la misma librería del backend ----------
Write-Host "`n[2/4] Validando conexión (SQLAlchemy + psycopg, igual que el backend)..." -ForegroundColor Cyan
$py = (Get-Command py -ErrorAction SilentlyContinue).Source
$pyArgs = @("-3")
if (-not $py) { $py = (Get-Command python -ErrorAction SilentlyContinue).Source; $pyArgs = @() }
if (-not $py) { throw "No encontré Python en tu PC. Instálalo (python.org) o avísame para usar otra validación." }

$venv = Join-Path $env:TEMP "ash-dbcheck"
try {
  if (-not (Test-Path "$venv\Scripts\python.exe")) {
    Write-Host "  Creando entorno temporal en $venv (solo para esta prueba)..."
    & $py @pyArgs -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno temporal de Python." }
    & "$venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check "sqlalchemy==2.1.10" "psycopg[binary]==3.3.10"
    if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar sqlalchemy/psycopg en el entorno temporal." }
  }
  $env:ASH_DB_CHECK = $dburl   # solo vive en este proceso; se borra en finally
  & "$venv\Scripts\python.exe" (Join-Path $PSScriptRoot "check_db.py")
  $check = $LASTEXITCODE
} finally {
  Remove-Item Env:\ASH_DB_CHECK -ErrorAction SilentlyContinue
}
if ($check -ne 0) {
  $dburl = $null
  throw "La conexión NO se validó (código $check). No se cambió nada en GCP. Revisa la contraseña en Supabase (Database > Settings > Reset password si hace falta)."
}
Write-Host "  Conexión validada." -ForegroundColor Green

if ($CheckOnly) { $dburl = $null; Write-Host "`nModo -CheckOnly: no se cambió nada en GCP." -ForegroundColor Green; exit 0 }

# ---------- 3. Confirmación y nueva versión del secreto ----------
Write-Host "`n[3/4] Actualizar el secreto $SECRET en $P" -ForegroundColor Cyan
$ok = Read-Host "  ¿Agregar una nueva versión de $SECRET? Escribe SI para continuar"
if ($ok -ne "SI") { $dburl = $null; Write-Host "  Cancelado. No se cambió nada." -ForegroundColor Yellow; exit 0 }

$tmp = [IO.Path]::GetTempFileName()
try {
  [IO.File]::WriteAllText($tmp, $dburl)   # sin salto de línea final
  & $GCLOUD secrets versions add $SECRET "--data-file=$tmp" --project $P
  if ($LASTEXITCODE -ne 0) { throw "Falló gcloud secrets versions add (código $LASTEXITCODE)." }
} finally {
  if (Test-Path $tmp) { Remove-Item $tmp -Force }
  $dburl = $null
}

# ---------- 4. Resumen ----------
Write-Host "`n[4/4] Versiones de $SECRET (solo metadatos):" -ForegroundColor Cyan
& $GCLOUD secrets versions list $SECRET --project $P --format="table(name,state,createTime)" --limit 5
Write-Host "`nListo. Siguiente paso: infrastructure\redeploy-step7.ps1" -ForegroundColor Green
