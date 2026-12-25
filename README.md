# AI Service Hub — Intelligent People Services

Mesa de servicio inteligente para equipos de Shared Services. El empleado escribe su solicitud en lenguaje natural; un **Router con IA (Gemini)** la clasifica, un **motor de reglas determinístico** decide prioridad, SLA y si requiere aprobación humana, y uno de **cuatro agentes especializados** (Payroll, Documents, Systems, HR Operations) responde con **RAG** sobre una base de conocimiento, o la escala a una persona. Todo queda trazado en tickets, historial y auditoría.

> Proyecto académico. **Todos los datos son sintéticos** (empresa ficticia Nova Corp). No usa información corporativa real.

## Demo

**Demo disponible a solicitud.** La aplicación en la nube permanece cerrada para proteger las cuentas de demostración y el costo del modelo de IA. Si quieres verla, [escríbeme por LinkedIn](https://www.linkedin.com/in/pamella-gallegos-rodriguez-74a8ba170/) y la vemos en una llamada.

También puedes probarla en tu equipo, sin costo, con los pasos de instalación local.

## Arquitectura (resumen)

Un solo servicio en **Cloud Run**: FastAPI expone la API `/api/v1` y sirve el frontend Next.js exportado. PostgreSQL (Supabase) guarda usuarios, tickets, mensajes, reglas, base de conocimiento con embeddings y auditoría. Gemini clasifica y redacta; las reglas de prioridad y autorización son código auditable. Secretos en Secret Manager.

```
Empleado/Admin → Next.js (estático) → FastAPI ─┬─ Auth JWT + RBAC + guardrails
                                               ├─ Router (Gemini, JSON validado)
                                               ├─ Motor de reglas (determinístico)
                                               ├─ 4 agentes + RAG (embeddings Gemini)
                                               └─ PostgreSQL (tickets, KB, auditoría)
```

## Requisitos

Python 3.12, Node 22, (opcional) Docker. Para producción: proyecto GCP con facturación, API key de Gemini y base PostgreSQL.

## Instalación y ejecución local (≈5 min, sin costo)

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                               # LLM_PROVIDER=mock no consume cuota
cd web && npm ci && npm run build && cd ..
uvicorn src.api.main:app --port 8000               # http://localhost:8000
```

Usuarios demo, solo para tu entorno local (contraseña `SoloLocal-Demo1`; se cambia con `DEMO_PASSWORD` antes del primer arranque): `laura.empleado@servicehub.demo`, `carlos.empleado@servicehub.demo`, `admin@servicehub.demo`.

Con Docker: `docker compose up --build` → http://localhost:8080

## API principal

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/health` | Estado de BD, vector store y LLM |
| POST | `/api/v1/auth/login` | Login (cookie httpOnly + Bearer) |
| POST | `/api/v1/query` | Solicitud → Router → reglas → agente/RAG → ticket |
| POST | `/api/v1/ingest` | Indexa un documento en la base de conocimiento (admin) |
| GET | `/api/v1/tickets` | Tickets propios (o todos si es admin) |
| POST | `/api/v1/tickets/{code}/decision` | Aprobación humana (admin) |
| GET | `/api/v1/metrics` | Indicadores del dashboard (admin) |

Documentación interactiva: `/docs` (OpenAPI).

## Pruebas

```bash
pytest --cov=src          # unitarias + integración + seguridad (cobertura ≥ 60 %)
```

## Despliegue en Google Cloud

Define antes el ID de tu proyecto: `$env:ASH_GCP_PROJECT = "tu-proyecto"`. En un entorno público, define también una `DEMO_PASSWORD` propia o desactiva `SEED_DEMO_DATA`.

`infrastructure/deploy.ps1` habilita las APIs, guarda los secretos en Secret Manager y despliega en Cloud Run. `infrastructure/stop-resources.ps1` elimina todo después de la evaluación.

## Resultados

45 pruebas automáticas (unitarias e integración) pasan con el modo `mock`, que no usa el modelo real. La precisión del Router con Gemini todavía no se ha medido de forma sistemática: se puede ejecutar la evaluación desde `/admin/analytics`, con los casos sintéticos de `data/eval/`.

## Limitaciones conocidas

- Base de conocimiento pequeña (16 documentos) y sintética.
- Sin MFA ni migraciones versionadas; el esquema se crea al arrancar.
- La búsqueda semántica es lineal y no está pensada para miles de documentos (ver ADR-002).
- No interpreta legislación laboral ni fiscal de ningún país.

## Cómo se hizo: dirección humana, asistencia de IA

- **Pam Gallegos:** idea, requerimientos, reglas de negocio, decisiones, despliegue y validación funcional.
- **ChatGPT:** apoyo en estrategia, revisión de arquitectura y control de calidad.
- **Claude:** implementación técnica: código, infraestructura como scripts, automatización, pruebas y documentación.

## Reutilización y atribución

Patrones adaptados del Bootcamp AI Engineer (DataPath): orquestador con agentes especializados, despliegue en Cloud Run y golden dataset de evaluación. El código de este repositorio es propio del proyecto. Proyecto final del AI Architect Bootcamp (Smart Data).
