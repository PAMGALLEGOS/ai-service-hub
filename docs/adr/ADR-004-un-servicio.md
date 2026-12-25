# ADR-004: Un solo servicio en Cloud Run (FastAPI sirve API y frontend)

**Estado:** Aceptado · **Fecha:** 2026-12-19

## Decisión
El frontend Next.js se exporta como sitio estático y FastAPI lo sirve junto con `/api/v1`. Se descartan Express (duplicaría el backend) y n8n (no indispensable para el alcance; el escalamiento vive en la API).

## Consecuencias
- Positivas: un despliegue, una URL HTTPS, cookies de sesión en el mismo origen (sin CORS), capa gratuita de Cloud Run.
- Negativas: frontend y API escalan juntos; aceptable para el volumen académico.
