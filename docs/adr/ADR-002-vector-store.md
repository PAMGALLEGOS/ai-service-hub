# ADR-002: Vector store dentro de PostgreSQL (embeddings en la tabla knowledge_base)

**Estado:** Aceptado · **Fecha:** 2026-12-19

## Contexto
La base de conocimiento del MVP tiene 16 documentos sintéticos (~16 chunks). Se necesita búsqueda semántica filtrada por agente, con costo cero y sin servicios adicionales que administrar.

## Decisión
Guardar los embeddings en la tabla `knowledge_base` de PostgreSQL (columna JSON) y calcular similitud coseno en la API, con filtro por agente, `top_k=3` y similitud mínima `0.15`.

## Opciones evaluadas
| Opción | Ventajas | Desventajas |
| --- | --- | --- |
| **Tabla en PostgreSQL** | Cero servicios extra, transaccional con los tickets, portable (SQLite en pruebas) | Búsqueda lineal: adecuada hasta unos miles de chunks |
| pgvector | Índices HNSW, escala a millones | Requiere extensión; mismo resultado con 16 chunks |
| Qdrant Cloud | Vector DB dedicada, usada en el curso | Otro servicio, otra credencial y otra latencia de red |

## Consecuencias
- Positivas: arquitectura más simple, un solo almacén, ingesta idempotente por `doc_id`.
- Negativas: no escala a corpus grandes. Camino de migración: activar `pgvector` en Supabase y cambiar solo `src/rag/vector_store.py`.
