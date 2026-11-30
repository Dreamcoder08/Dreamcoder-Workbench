#!/usr/bin/env bash
# Give every Google Chrome profile the Dreamcoder accent colour.
#
# Usage: install-chrome-theme.sh [--mode dark|light] [--uninstall]
#
# Sets each profile's "Customize Chrome" colour (dreamcoder_theme.chrome_theme)
# from tokens.json; Chrome builds its light and dark palettes from it and keeps
# following the system mode. Chrome rewrites its preferences on exit, so this
# refuses to run while Chrome is open. The first run copies each Preferences to
# Preferences.dreamcoder-backup; --uninstall restores them. Default mode: dark.
set -euo pipefail

DOTS_DIR="${DREAMCODER_DOTS_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
CHROME_HOME="${CHROME_HOME:-${XDG_CONFIG_HOME:-${HOME}/.config}/google-chrome}"

usage() { sed -n '4p' "$0" | sed 's/^# //' >&2; }

MODE=dark
ACTION=install
while [[ $# -gt 0 ]]; do
  case "$1" in
  --mode)
    MODE="${2:-}"
    shift 2 || true
    ;;
  --uninstall)
    ACTION=uninstall
    shift
    ;;
  *)
    usage
    exit 2
    ;;
  esac
done
if [[ "$MODE" != dark && "$MODE" != light ]]; then
  printf 'mode must be dark or light, got %s\n' "${MODE:-nothing}" >&2
  usage
  exit 2
fi

if pgrep -x chrome >/dev/null 2>&1; then
  printf '❌ Chrome is running; close Chrome first (it rewrites its preferences on exit)\n' >&2
  exit 1
fi

arg="$MODE"
[[ "$ACTION" == uninstall ]] && arg=--uninstall
PYTHONPATH="${DOTS_DIR}/src${PYTHONPATH:+:${PYTHONPATH}}" \
  python3 -m dreamcoder_theme.chrome_theme "$arg" "$CHROME_HOME"
