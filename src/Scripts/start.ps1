[CmdletBinding()]
param(
    [ValidateSet("up", "down", "status", "export", "build", "import",
                 "iniciar", "parar", "estado", "exportar", "instalar")]
    [string]$Action = "up"
)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$compose = Join-Path $raiz "src/Docker/compose.yaml"
$portaApi = if ($env:TQ_HTTP_PORT) { $env:TQ_HTTP_PORT } else { "8000" }
$portaScada = if ($env:TQ_SCADA_PORT) { $env:TQ_SCADA_PORT } else { "8080" }
if (-not $env:TQ_SCADA_API) { $env:TQ_SCADA_API = "http://127.0.0.1:$portaApi" }
if (-not $env:TQ_CORS_ORIGINS) {
    $env:TQ_CORS_ORIGINS = "http://127.0.0.1:$portaScada,http://localhost:$portaScada"
}

function Executar-Compose {
    & docker compose -f $compose @args
    if ($LASTEXITCODE -ne 0) { throw "Docker Compose falhou com código $LASTEXITCODE." }
}

function Iniciar-Importacao {
    Executar-Compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py --inicializar
}

switch ($Action) {
    { $_ -in @("build", "instalar") } { Executar-Compose build }
    "up" {
        Executar-Compose up --wait campo backend streamlit scadabr
        Iniciar-Importacao
    }
    "iniciar" {
        Executar-Compose up --wait campo backend streamlit scadabr
        Iniciar-Importacao
    }
    "down" { Executar-Compose down --remove-orphans }
    "parar" { Executar-Compose stop }
    "status" { Executar-Compose ps }
    "estado" { Executar-Compose ps }
    "export" {
        Executar-Compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py
    }
    "exportar" {
        Executar-Compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py
    }
    "import" { Executar-Compose run --rm --no-deps importador }
}
