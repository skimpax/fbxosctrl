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

# Vérifie si l'utilisateur a déjà fourni l'option -c ou -h/--help/--version
HAS_CONF=false
SKIP_CONF=false
for arg in "$@"; do
    case "$arg" in
        -c) HAS_CONF=true ;;
        -h|--help|--version) SKIP_CONF=true ;;
    esac
done

if [ "$HAS_CONF" = true ] || [ "$SKIP_CONF" = true ]; then
    exec "$PYTHON_BIN" "$REPO_DIR/fbxosctrl.py" "$@"
else
    exec "$PYTHON_BIN" "$REPO_DIR/fbxosctrl.py" -c "$DEFAULT_CONF" "$@"
fi
