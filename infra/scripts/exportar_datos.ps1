# Exporta la base de datos LOCAL (la de desarrollo, con los datos reales) a un volcado
# que se sube a la máquina y se restaura con infra/scripts/restaurar.sh (RF-009).
# Uso, desde la raíz del repositorio:  .\infra\scripts\exportar_datos.ps1
# El volcado NO se versiona (*.dump está en .gitignore): contiene datos, no credenciales.
param(
    [string]$Salida = "playbook-datos.dump"
)

$ErrorActionPreference = "Stop"
$compose = "infra/docker-compose.yml"

# Se escribe dentro del contenedor y se copia con `cp`: redirigir binario por la tubería de
# PowerShell lo corrompe.
docker compose -f $compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/playbook-datos.dump'
docker compose -f $compose cp postgres:/tmp/playbook-datos.dump $Salida

if (-not (Test-Path $Salida) -or (Get-Item $Salida).Length -eq 0) {
    throw "El volcado quedó vacío o no se creó: $Salida"
}
"Volcado listo: $Salida ($([math]::Round((Get-Item $Salida).Length / 1MB, 1)) MB)"
