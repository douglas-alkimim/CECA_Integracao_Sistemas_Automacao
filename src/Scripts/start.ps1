[CmdletBinding()]
param(
    [ValidateSet("up", "down", "status", "export", "build", "import",
                 "iniciar", "parar", "estado", "exportar", "instalar")]
    [string]$Action = "up"
)

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$arquivosCompose = @("-f", (Join-Path $raiz "src/Docker/compose.yaml"))
# Os projetos de teste recebem um banco próprio, mesmo se iniciados na árvore principal.
$ensaio = $env:COMPOSE_PROJECT_NAME -match '^tq100-(ensaio-|aud|w003)'
if ($ensaio) {
    $arquivosCompose += @("-f", (Join-Path $raiz "src/Tests/Integracao/substituto.yaml"))
}
$portaApi = if ($env:TQ_HTTP_PORT) { $env:TQ_HTTP_PORT } else { "8000" }
$portaStreamlit = if ($env:TQ_STREAMLIT_PORT) { $env:TQ_STREAMLIT_PORT } else { "8501" }
$portaScada = if ($env:TQ_SCADA_PORT) { $env:TQ_SCADA_PORT } else { "8080" }
if ($env:TQ_HTTP_PORT -and -not $env:TQ_SCADA_API) { $env:TQ_SCADA_API = "http://127.0.0.1:$portaApi" }
if (-not $env:TQ_CORS_ORIGINS) {
    $env:TQ_CORS_ORIGINS = "http://127.0.0.1:$portaScada,http://localhost:$portaScada"
}

function Executar-Compose {
    & docker compose @arquivosCompose @args
    if ($LASTEXITCODE -ne 0) { throw "Docker Compose falhou (status $LASTEXITCODE)." }
}

function Iniciar-Servicos {
    $servicos = @("backend", "streamlit", "scadabr")
    if (-not $env:TQ_HOST_EQUIPAMENTO -or $env:TQ_HOST_EQUIPAMENTO -eq "campo") {
        $servicos += "campo"
    }
    Executar-Compose up --wait @servicos
}

function Iniciar-Importacao {
    Executar-Compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py --inicializar
}

function Abrir-IHMs {
    # Uma aba extra do Streamlit iniciaria outra coleta durante os ensaios.
    if ($ensaio -or $env:TQ_ABRIR_IHMS -eq "0") { return }

    foreach ($url in "http://127.0.0.1:$portaStreamlit/", "http://127.0.0.1:$portaScada/ScadaBR/") {
        try {
            Start-Process -FilePath $url
        } catch {
            Write-Warning "Abra $url manualmente no navegador."
        }
    }
}

switch ($Action) {
    { $_ -in @("build", "instalar") } { Executar-Compose build }
    { $_ -in @("up", "iniciar") } {
        Iniciar-Servicos
        Iniciar-Importacao
        Abrir-IHMs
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
