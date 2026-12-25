# ADR-003: La IA clasifica; las reglas deciden prioridad y aprobación

**Estado:** Aceptado · **Fecha:** 2026-12-19

## Contexto
En nómina y RH, una prioridad o una autorización equivocada tiene impacto financiero y de cumplimiento. Las decisiones críticas deben ser repetibles y auditables.

## Decisión
El LLM solo propone agente, confianza y si la solicitud pide un cambio. Un motor de reglas en Python (`src/rules/priority_engine.py`, reglas PR-001 a PR-099) decide prioridad, SLA, si se pide aclaración (confianza < 0.6) y si se requiere aprobación humana. Ningún agente tiene herramientas para ejecutar pagos o cambios de datos.

## Consecuencias
- Positivas: mismas entradas producen siempre la misma salida; 100 % de cobertura de pruebas en reglas; cada decisión queda en `ticket_history` con el código de regla.
- Negativas: las reglas por palabra clave requieren mantenimiento; se revisan con el equipo funcional.
