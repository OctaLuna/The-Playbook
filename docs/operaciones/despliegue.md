# Guía operativa: despliegue y mantenimiento

Cubre RF-008, RF-011 y RNF-001 de `specs/005-despliegue/spec.md`. Decisión de fondo en
[`docs/adr/0003-despliegue-vm-azure-compose.md`](../adr/0003-despliegue-vm-azure-compose.md).
Aquí no va ninguna credencial: se escriben solo en el `.env` de la máquina.

## 1. Crear la máquina

1. En Azure, crear una VM Ubuntu 24.04 de 4 vCPU y 8 GiB en una región que permita la política de
   la suscripción (North Central US en la cuenta de estudiantes) y activar un disco de al menos
   30 GB.
2. Reservar una **IP pública estática** y darle un nombre DNS (`<nombre>.<región>.cloudapp.azure.com`).
3. Reglas de red de entrada: `80` y `443` desde cualquier origen; `22` **solo** desde la IPv4 de
   quien administra. Nada más.
4. Opcional pero recomendado: 2 GB de swap (`fallocate -l 2G /swapfile`, `mkswap`, `swapon`).

## 2. Preparar la máquina

```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"      # cerrar sesión y volver a entrar
git clone https://github.com/OctaLuna/The-Playbook.git ~/The-Playbook
cd ~/The-Playbook && git checkout data/5-ligas-reales   # o la rama vigente
```

## 3. Configurar `.env`

Copiar `.env.production.example` a `.env`, con permisos `600`, y completar los valores. Las
variables obligatorias hacen fallar el arranque con su nombre si faltan. Las credenciales de AWS
las escribe quien administra, directamente en la máquina; nunca en el repositorio ni en el chat.

## 4. Primer despliegue

```bash
./infra/scripts/deploy.sh
```

Actualiza el código, construye las imágenes, levanta Postgres y Redis, aplica las migraciones
y recién entonces levanta API, worker, planificador, frontend y Caddy. Si la migración falla, el
script se detiene antes de atender tráfico.

Comprobar: `curl https://<dominio>/health` debe responder `{"status":"ok","database":"ok","cache":"ok"}`.

## 5. Cargar los datos

- **Histórico (2021/22 a 2025/26):** desde una máquina con el histórico, exportar con
  `infra/scripts/exportar_datos.ps1`, copiar el volcado y restaurar con
  `./infra/scripts/restaurar.sh <archivo.dump>`.
- **Temporada en curso:** `docker compose --env-file .env -f infra/docker-compose.prod.yml exec worker python -m ml.data.ingesta --temporada 2026-27`
  (con `--solo-verificar` solo comprueba alias). Es idempotente: repetirla no duplica nada.
  Después, el planificador la repite cada 6 horas.
- **Predicciones:** el planificador las genera cada hora para los partidos de los próximos 7 días.
  Para reconstruir el historial de la temporada:
  `... exec worker python -m workers.tasks.backfill_predictions 2026-08-01 <hoy>` y luego
  `... exec worker python -c "from workers.tasks.update_track_record import update_track_record as t; print(t())"`.

## 6. Actualizar a una versión nueva

```bash
cd ~/The-Playbook && ./infra/scripts/deploy.sh
```

El script hace `git pull --ff-only`, reconstruye, migra y reinicia solo lo que cambió.

## 7. Respaldo y restauración

- `./infra/scripts/respaldo.sh` genera `/var/backups/playbook/playbook-<fecha>.dump` y conserva
  7 días. Hay un `cron` diario a las 06:30 UTC.
- `./infra/scripts/restaurar.sh <archivo>` restaura. Probar siempre primero en una base temporal.

## 8. Los partidos de demostración ya no hacen falta

La lista se alimenta del calendario real (spec 006) y se renueva sola cada 6 horas. Si la fuente
de calendario cae, se conservan los datos y se reintenta en el siguiente ciclo. Los fixtures de
`ml.data.demo_fixture` quedan solo para pruebas locales.

## 9. Si se agota el crédito o la máquina se apaga

1. Reactivar o recrear la VM; la IP estática y el DNS se conservan si no se borró el recurso.
2. `./infra/scripts/deploy.sh` y, si la base se perdió, restaurar el último respaldo.
3. Para ahorrar crédito, apagar (desasignar) la VM cuando nadie la use. Los contenedores tienen
   `restart: unless-stopped` y vuelven solos al encender.

## 10. Costos y seguridad

Fijar alertas de presupuesto en Azure y en AWS (Bedrock). Rotar la clave de AWS tras la revisión
académica. Solo Caddy publica puertos; Postgres y Redis son internos.
