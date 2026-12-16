#!/usr/bin/env bash
set -euo pipefail

env_dir="$HOME/.local/share/github-download-directory/.venv"
python="$env_dir/bin/python"
case "$OSTYPE" in
    msys*|cygwin*) python="$env_dir/Scripts/python.exe" ;;
esac
if [[ ! -x $python ]]; then
    command -v uv >/dev/null || {
        echo 'Installa uv da https://docs.astral.sh/uv/ e riprova.' >&2
        exit 1
    }
    uv venv --python '>=3.10' "$env_dir"
fi

shell=bash
if [[ ${SHELL:-} == */zsh ]]; then shell=zsh; fi
exec "$python" "$(dirname "$0")/install.py" --shell "$shell" "$@"
