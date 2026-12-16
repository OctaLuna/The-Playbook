# Quickstart: Validación manual del despliegue en línea

**Basado en:** `specs/005-despliegue/spec.md`, `plan.md` y `contracts/operacion.md`.

Este documento valida el sistema **ya desplegado**. Cada escenario termina con una línea de evidencia que el operador completa (fecha, quién, resultado). La guía para construir el despliegue es `docs/operaciones/despliegue.md`.

Sustituye `<URL>` por la dirección pública del sistema.

---

## Escenario 1 — Recorrido completo desde una red ajena (Historia 1, RF-001, RF-002)

1. Desde un dispositivo **fuera de la red del equipo** (por ejemplo, datos móviles), abre `https://<URL>`.
2. Comprueba que el navegador marca la conexión como segura y que la lista muestra partidos próximos con probabilidades.
3. Abre la ficha de un partido de la Premier: debe mostrar las señales, la explicación y las evidencias enlazadas.
4. Escribe una pregunta de seguimiento y verifica que responde.
5. Abre el panel de track record: tres mercados, con el tamaño real de la muestra.
6. Abre las herramientas del navegador: no debe haber errores en la consola ni llamadas a `localhost`.

**Evidencia:** _fecha · quién · dispositivo/red · resultado_

## Escenario 2 — Solo la entrada web está expuesta (Historia 4, RF-004)

```bash
nmap -Pn -p 22,80,443,3000,5432,6379,8000 <URL>
```

Esperado: 80 y 443 abiertos; 5432, 6379, 8000 y 3000 cerrados o filtrados. El 22 debe estar filtrado desde cualquier IP que no sea la del operador.

**Evidencia:** _fecha · quién · salida del escaneo_

## Escenario 3 — Redirección y certificado (RF-003)

```bash
curl -sI http://<URL> | head -3        # 301/308 hacia https://
curl -sI https://<URL> | head -3       # 200, sin error de certificado
```

**Evidencia:** _fecha · quién · resultado_

## Escenario 4 — Comprobación de salud (RF-012)

```bash
curl -s https://<URL>/api/health        # {"status":"ok","database":"ok","cache":"ok"}
```

Para ver el fallo: en la máquina, `docker compose -f infra/docker-compose.prod.yml stop redis`, repetir (esperado: 503 con `"cache":"error"`) y volver a levantar Redis.

**Evidencia:** _fecha · quién · resultado_

## Escenario 5 — Reinicio de la máquina (Historia 2, RF-007)

1. Reinicia la máquina desde el portal.
2. Espera 5 minutos sin tocar nada.
3. Repite el Escenario 1, pasos 1-5. Los datos deben seguir ahí.

**Evidencia:** _fecha · quién · minutos que tardó en recuperarse_

## Escenario 6 — Renovar los partidos de demostración (Historia 3, RF-011)

1. Comprueba si la lista tiene partidos próximos. Si están caducados, sigue.
2. Ejecuta el comando de renovación de `docs/operaciones/despliegue.md`.
3. Recarga la lista: deben aparecer partidos próximos con predicción.

**Evidencia:** _fecha · quién · resultado_

## Escenario 7 — Respaldo y restauración (Historia 3, RF-009, RF-013)

1. Ejecuta `infra/scripts/respaldo.sh` y anota el archivo generado.
2. En una instalación limpia (otra máquina o `docker compose down -v`), ejecuta `infra/scripts/restaurar.sh <archivo>`.
3. Compara los conteos:
   ```sql
   SELECT (SELECT count(*) FROM partidos) AS partidos, (SELECT count(*) FROM predicciones) AS predicciones;
   ```

**Evidencia:** _fecha · quién · conteos antes y después_

## Escenario 8 — Ningún secreto en el repositorio (Historia 4, RF-006)

```bash
cd backend && pytest tests/unit/test_secretos_versionados.py -q
```

**Evidencia:** _fecha · quién · resultado_

## Escenario 9 — Reconstrucción desde cero (Historia 2, RNF-001)

Con el cronómetro en marcha, una persona que **no escribió la guía** levanta el sistema en una máquina nueva siguiendo solo `docs/operaciones/despliegue.md`. Anota los pasos donde se atascó: son defectos de la guía.

**Evidencia:** _fecha · quién · tiempo total · defectos encontrados en la guía_
