[CmdletBinding()]
param(
    [ValidateSet("instalar", "campo", "backend", "streamlit", "scadabr", "iniciar", "parar", "estado", "exportar", "importar")]
    [string]$Acao = "iniciar"
)

$ErrorActionPreference = "Stop"
$raizProjeto = Split-Path -Parent $PSScriptRoot
$composeTq = Join-Path $PSScriptRoot "compose.yaml"
# Bases novas da entrega usam a exportação nativa qualificada como entrada.
if (-not $env:TQ_SCADA_PROJECT -and (Test-Path -LiteralPath (Join-Path $raizProjeto "Entrega/scadabr.json"))) {
    $env:TQ_SCADA_PROJECT = "../Entrega/scadabr.json"
}
function Executar-Compose {
    & docker compose -f $composeTq @args
    if ($LASTEXITCODE -ne 0) { throw "Docker Compose falhou com código $LASTEXITCODE." }
}
switch ($Acao) {
    "instalar" { Executar-Compose build }
    "campo" { Executar-Compose up --wait campo }
    "backend" { Executar-Compose up --wait backend }
    "streamlit" { Executar-Compose up --wait streamlit }
    "scadabr" {
        Executar-Compose up --wait scadabr
        Executar-Compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py --inicializar
    }
    "iniciar" {
        Executar-Compose up --wait campo backend streamlit scadabr
        Executar-Compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py --inicializar
    }
    "importar" {
        Executar-Compose up --wait scadabr
        Executar-Compose run --rm --no-deps importador
    }
    "exportar" {
        # Só consulta a instância instalada. Nenhum objeto é reimportado nesta operação.
        Executar-Compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py
    }
    "estado" { Executar-Compose ps }
    "parar" { Executar-Compose stop }
}
