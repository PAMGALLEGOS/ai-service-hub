# ADR-001: Usar Gemini (Google AI) como modelo base

**Estado:** Aceptado · **Fecha:** 2026-12-19

## Contexto
El Router necesita clasificar solicitudes en español con salida JSON estructurada, y los agentes necesitan redactar respuestas breves con contexto (RAG). El proyecto debe desplegarse en Google Cloud con costo cercano a cero y entregarse en 24 horas.

## Decisión
Gemini (`gemini-3.5-flash`, configurable por `GEMINI_MODEL`) para clasificación y respuesta, y `gemini-embedding-001` (768 dimensiones) para embeddings, a través del SDK `google-genai`.

## Opciones evaluadas
| Opción | Ventajas | Desventajas |
| --- | --- | --- |
| **Gemini Flash** | Capa gratuita, salida JSON con esquema, mismo proveedor que la nube, usado en el curso | Límites por minuto en capa gratuita; los datos de la capa gratuita pueden usarse para mejorar el producto |
| OpenAI GPT | Calidad alta, ecosistema amplio | Costo por token desde la primera llamada; otro proveedor y otra llave |
| Modelo local (Ollama) | Sin costo por token, privacidad | Requiere GPU o VM; no cabe en Cloud Run gratuito |

## Consecuencias
- Positivas: US$0 en la demo; JSON validado contra esquema; un solo proveedor de nube.
- Negativas: dependencia de cuota; mitigado con un **respaldo determinístico** (`LLM_PROVIDER=mock` y fallback por palabras clave si la API falla) para que el servicio nunca se caiga.
- Datos 100 % sintéticos, por lo que el uso de la capa gratuita es aceptable. Para datos reales se usaría Vertex AI con contrato empresarial.

## Criterio de revisión
Si la precisión del Router baja de 85 % en el golden dataset o la latencia p95 supera 4 s, evaluar un modelo mayor o few-shot.
