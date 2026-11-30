#!/usr/bin/env bash
# Install the Dreamcoder SDDM login screen.
#
# Usage: install-sddm-theme.sh [--mode dark|light] [--uninstall]
#
# Renders theme.conf from tokens.json (dreamcoder_theme.sddm_theme), links the
# sddm-astronaut-theme QML next to it in ${SDDM_THEMES_DIR}/dreamcoder and sets
# [Theme] Current=dreamcoder in ${SDDM_CONF}. The login screen runs before any
# session, so it takes one mode (default dark); rerun with --mode to change it.
# The first install backs up ${SDDM_CONF} to ${SDDM_CONF}.dreamcoder-backup;
# --uninstall restores it and removes the theme.
set -euo pipefail

DOTS_DIR="${DREAMCODER_DOTS_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
THEMES_DIR="${SDDM_THEMES_DIR:-/usr/share/sddm/themes}"
CONF="${SDDM_CONF:-/etc/sddm.conf}"
BASE="${THEMES_DIR}/${SDDM_BASE_THEME:-sddm-astronaut-theme}"
THEME="${THEMES_DIR}/dreamcoder"
BACKUP="${CONF}.dreamcoder-backup"
MARKER=".dreamcoder-generated"
# Root-owned paths need sudo; tests run against a sandbox with AS_ROOT="".
AS_ROOT="${AS_ROOT-sudo}"

usage() { sed -n '4p' "$0" | sed 's/^# //' >&2; }
die() {
  printf '❌ %s\n' "$*" >&2
  exit 1
}
root() { ${AS_ROOT:+$AS_ROOT} "$@"; }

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

ours() { [[ -e "${THEME}/${MARKER}" ]]; }

if [[ "$ACTION" == uninstall ]]; then
  if [[ -e "$BACKUP" ]]; then
    root mv "$BACKUP" "$CONF"
    printf '✓ restored %s\n' "$CONF"
  fi
  if ours; then
    root rm -rf "$THEME"
    printf '✓ removed %s\n' "$THEME"
  fi
  exit 0
fi

[[ -f "${BASE}/Main.qml" ]] ||
  die "${BASE} not found: install sddm-astronaut-theme first (https://github.com/Keyitdev/sddm-astronaut-theme)"
if [[ -e "$THEME" ]] && ! ours; then
  die "${THEME} exists but was not created by this script; move it away first"
fi

stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
PYTHONPATH="${DOTS_DIR}/src${PYTHONPATH:+:${PYTHONPATH}}" \
  python3 -m dreamcoder_theme.sddm_theme "$MODE" "$stage"
for entry in Main.qml Components Assets Fonts Backgrounds translations; do
  [[ -e "${BASE}/${entry}" ]] && ln -s "${BASE}/${entry}" "${stage}/${entry}"
done
: >"${stage}/${MARKER}"

root rm -rf "$THEME"
# Plain -R (not -a): files take the installing user, root, not the stager.
root cp -RP "$stage" "$THEME"
root chmod -R u=rwX,go=rX "$THEME"

# Back up once, so reinstalls never overwrite the pre-Dreamcoder config.
if [[ ! -e "$BACKUP" ]]; then
  if [[ -e "$CONF" ]]; then root cp -p "$CONF" "$BACKUP"; else root touch "$BACKUP"; fi
fi
current="$(cat "$CONF" 2>/dev/null || true)"
python3 - "$current" >"${stage}/sddm.conf" <<'PY'
import sys

lines = sys.argv[1].splitlines()
out, in_theme, done = [], False, False
for line in lines:
    stripped = line.strip()
    if stripped.startswith("["):
        if in_theme and not done:
            out.append("Current=dreamcoder")
            done = True
        in_theme = stripped == "[Theme]"
    elif in_theme and stripped.split("=", 1)[0].strip() == "Current":
        if not done:
            out.append("Current=dreamcoder")
            done = True
        continue
    out.append(line)
if in_theme and not done:
    out.append("Current=dreamcoder")
    done = True
if not done:
    out += ([""] if out else []) + ["[Theme]", "Current=dreamcoder"]
print("\n".join(out))
PY
root install -m 644 "${stage}/sddm.conf" "$CONF"
printf '✓ Dreamcoder %s login screen installed: %s\n' "$MODE" "$THEME"
printf '  Preview: sddm-greeter-qt6 --test-mode --theme %s\n' "$THEME"
