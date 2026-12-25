# Apagado después de la evaluación: elimina servicio, imágenes, secretos y cuentas de servicio de AI Service Hub.
$P = $env:ASH_GCP_PROJECT; if (-not $P) { throw "Define ASH_GCP_PROJECT con el ID de tu proyecto de Google Cloud." }; $R = "us-central1"
gcloud run services delete ai-service-hub --region $R --project $P --quiet
gcloud artifacts repositories delete ash --location $R --project $P --quiet
foreach ($s in "ash-gemini-api-key", "ash-database-url", "ash-jwt-secret") { gcloud secrets delete $s --project $P --quiet }
foreach ($sa in "ash-runtime", "ash-build") { gcloud iam service-accounts delete "$sa@$P.iam.gserviceaccount.com" --project $P --quiet }
Write-Host "Listo. Pausa el proyecto de Supabase, revoca la API key de Gemini en AI Studio y revisa Facturación."
