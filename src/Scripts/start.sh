#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
COMPOSE="$ROOT/src/Docker/compose.yaml"
ACTION="${1:-up}"
[ "$#" -gt 0 ] && shift
PORTA_API="${TQ_HTTP_PORT:-8000}"
PORTA_SCADA="${TQ_SCADA_PORT:-8080}"
if [ -n "${TQ_HTTP_PORT:-}" ]; then : "${TQ_SCADA_API:=http://127.0.0.1:$PORTA_API}"; fi
: "${TQ_CORS_ORIGINS:=http://127.0.0.1:$PORTA_SCADA,http://localhost:$PORTA_SCADA}"
export TQ_SCADA_API TQ_CORS_ORIGINS

ENSAIO=0
case "${COMPOSE_PROJECT_NAME:-}" in
    tq100-ensaio-*|tq100-aud*|tq100-w003*) ENSAIO=1 ;;
esac

compose() {
    if [ "$ENSAIO" = 1 ]; then
        set -- -f "$ROOT/src/Tests/Integracao/substituto.yaml" "$@"
    fi
    # No Git Bash, /projeto/ pertence ao contêiner e deve chegar intacto ao Docker.
    MSYS2_ARG_CONV_EXCL="/projeto/${MSYS2_ARG_CONV_EXCL:+;$MSYS2_ARG_CONV_EXCL}" \
        docker compose -f "$COMPOSE" "$@"
}

iniciar_importacao() {
    compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py --inicializar
}

abrir_url() {
    case "$(uname -s)" in
        Darwin) abridor=open ;;
        MINGW*|MSYS*|CYGWIN*) abridor=explorer.exe ;;
        *) abridor=xdg-open ;;
    esac
    if ! "$abridor" "$1" >/dev/null 2>&1; then
        printf 'Abra manualmente no navegador: %s\n' "$1" >&2
    fi
}

abrir_ihms() {
    # Uma aba extra do Streamlit iniciaria outra coleta durante os ensaios.
    if [ "$ENSAIO" = 1 ] || [ "${TQ_ABRIR_IHMS:-1}" = 0 ]; then return 0; fi
    # Alguns navegadores mantêm o processo do abridor ativo até a janela fechar.
    abrir_url "http://127.0.0.1:${TQ_STREAMLIT_PORT:-8501}/" &
    abrir_url "http://127.0.0.1:$PORTA_SCADA/ScadaBR/" &
}

case "$ACTION" in
    build|instalar)
        compose build
        ;;
    up|iniciar)
        set -- backend streamlit scadabr
        if [ "${TQ_HOST_EQUIPAMENTO:-campo}" = campo ]; then set -- "$@" campo; fi
        compose up --wait "$@"
        iniciar_importacao
        abrir_ihms
        ;;
    down)
        compose down --remove-orphans
        ;;
    parar)
        compose stop
        ;;
    status|estado)
        compose ps
        ;;
    export|exportar)
        compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py
        ;;
    import)
        compose run --rm --no-deps importador
        ;;
    *)
        echo "Uso: $0 {up|down|status|export|build|import}" >&2
        exit 2
        ;;
esac
