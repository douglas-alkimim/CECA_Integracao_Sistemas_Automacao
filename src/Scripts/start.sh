#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
COMPOSE="$ROOT/src/Docker/compose.yaml"
ACTION="${1:-up}"
[ "$#" -gt 0 ] && shift
PORTA_API="${TQ_HTTP_PORT:-8000}"
PORTA_SCADA="${TQ_SCADA_PORT:-8080}"
: "${TQ_SCADA_API:=http://127.0.0.1:$PORTA_API}"
: "${TQ_CORS_ORIGINS:=http://127.0.0.1:$PORTA_SCADA,http://localhost:$PORTA_SCADA}"
export TQ_SCADA_API TQ_CORS_ORIGINS

compose() {
    docker compose -f "$COMPOSE" "$@"
}

iniciar_importacao() {
    compose run --rm --no-deps --entrypoint python importador -B /projeto/exportar.py --inicializar
}

case "$ACTION" in
    build|instalar)
        compose build
        ;;
    up|iniciar)
        compose up --wait campo backend streamlit scadabr
        iniciar_importacao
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
