# STATE — The Playbook (actualizado 2026-12-16)

## Estado
- **Desplegado y funcionando:** https://theplaybook.northcentralus.cloudapp.azure.com (VM Azure,
  Docker Compose + Caddy, HTTPS). `/health` real. e2e Playwright 10/10 sobre la URL pública.
- Rama `data/5-ligas-reales` (PR #43 → `develop`, sin mergear). Backend: 311 passed / 1 skipped;
  `audit:sdd`: 64 RF, 186 tareas, 0 errores.
- Datos: 10 494 partidos (21/22 a 26/27). Calendario real 2026/27 de 4 ligas (openfootball) y
  resultados de 5 (Football-Data), ingesta cada 6 h. Predicciones a 7 días.

## Cómo operar
- Guía: `docs/operaciones/despliegue.md`. Entrar: `ssh azureuser@<IP>` con la clave `.pem` local.
- Desplegar: `./infra/scripts/deploy.sh`. Ingesta manual: `python -m ml.data.ingesta --temporada 2026-27`.
- Respaldo diario por cron (06:30 UTC) en `/var/backups/playbook`.

## Decisiones (con su porqué)
- VM única + Compose (ADR 0003): mismo modelo que desarrollo, cabe en el crédito de estudiantes.
- Clave AWS de desarrollo reutilizada en producción (el usuario no pudo crear otra IAM): rotar tras la revisión.
- Partido jugado inmutable y clave `(liga, local, visitante)` por temporada. Una predicción en vivo
  generada después del kickoff real se borra en la ingesta (Art. IV); las `backtest-*` se conservan.

## Pendiente
- Backfill de 2026/27 corriendo en la VM (`backfill_predictions 2026-10-01 2026-12-16`); luego
  `update_track_record`.
- Del usuario: alertas de presupuesto Azure/AWS (005 T022), probar desde celular con datos móviles
  (T024), rotar la clave AWS, apagar la VM si no se usa para ahorrar crédito.
- Deuda: calibración persistida (ADR), cuotas reales (007), calendario Ligue 1, advertencia sklearn
  `y_prob` con datos reales, worktrees `pb-audit`/`pb-t022`/`pb-alias` y stash sin decidir.
