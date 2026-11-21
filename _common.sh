# Shared Linux launcher helpers for this project (sourced by *.sh scripts).

set -eu

_script_path="${0}"
if command -v readlink >/dev/null 2>&1; then
    _resolved="$(readlink -f -- "$0" 2>/dev/null || true)"
    if [ -n "$_resolved" ]; then
        _script_path="$_resolved"
    fi
fi

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$_script_path")" && pwd)"
cd "$SCRIPT_DIR"

export PYTHONIOENCODING=utf-8

find_python() {
    if [ -x "$SCRIPT_DIR/.venv/bin/python" ]; then
        printf '%s\n' "$SCRIPT_DIR/.venv/bin/python"
    elif [ -x "$SCRIPT_DIR/venv/bin/python" ]; then
        printf '%s\n' "$SCRIPT_DIR/venv/bin/python"
    elif command -v python3 >/dev/null 2>&1; then
        command -v python3
    elif command -v python >/dev/null 2>&1; then
        command -v python
    else
        printf '%s\n' "Error: python3 not found. Please install Python 3.9+." >&2
        exit 1
    fi
}

PYTHON="$(find_python)"

set_title() {
    if [ -t 1 ]; then
        printf '\033]0;%s\007' "$1"
    fi
}
