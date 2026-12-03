#!/usr/bin/env bash
set -euo pipefail

# Résout le chemin réel du script (gère les liens symboliques dans /usr/local/bin)
SOURCE="${BASH_SOURCE[0]}"
while [ -L "$SOURCE" ]; do
    DIR="$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)"
    SOURCE="$(readlink "$SOURCE")"
    [[ $SOURCE != /* ]] && SOURCE="$DIR/$SOURCE"
done
REPO_DIR="$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)"

# Sélectionne le Python du venv si disponible, sinon python3 système
if [ -x "$REPO_DIR/.venv/bin/python" ]; then
    PYTHON_BIN="$REPO_DIR/.venv/bin/python"
else
    PYTHON_BIN="python3"
fi

# Répertoire de configuration par défaut
DEFAULT_CONF="${FBXOSCTRL_CONF:-$HOME/.fbxosctrl}"
mkdir -p "$DEFAULT_CONF"

# Inspecte les arguments pour détecter -c, -h/--help/--version et le raccourci --ip
HAS_CONF=false
SKIP_CONF=false
IP_SHORTCUT=false
FILTERED_ARGS=()

for arg in "$@"; do
    case "$arg" in
        -c)
            HAS_CONF=true
            FILTERED_ARGS+=("$arg")
            ;;
        -h|--help|--version)
            SKIP_CONF=true
            FILTERED_ARGS+=("$arg")
            ;;
        --ip)
            IP_SHORTCUT=true
            FILTERED_ARGS+=("--dhcpleases")
            ;;
        *)
            FILTERED_ARGS+=("$arg")
            ;;
    esac
done

CMD=("$PYTHON_BIN" "$REPO_DIR/fbxosctrl.py")
if [ "$HAS_CONF" = false ] && [ "$SKIP_CONF" = false ]; then
    CMD+=(-c "$DEFAULT_CONF")
fi
CMD+=("${FILTERED_ARGS[@]}")

if [ "$IP_SHORTCUT" = true ]; then
    "${CMD[@]}" | grep -E "^([0-9]+#|List of)"
else
    exec "${CMD[@]}"
fi
