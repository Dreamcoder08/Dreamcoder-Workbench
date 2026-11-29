#!/usr/bin/env bash
set -euo pipefail
ENV_FILE="${DREAMCODER_DOTS_ENV:-${0%/*}/dreamcoder-env.sh}"
# shellcheck source=/dev/null
[[ -f "${ENV_FILE}" ]] && source "${ENV_FILE}"
LIGHT_START="${DREAMCODER_LIGHT_START:-7}"
DARK_START="${DREAMCODER_DARK_START:-18}"
HOUR="$(date +%H)"
EXPECTED="dark"
if ((10#${HOUR} >= LIGHT_START && 10#${HOUR} < DARK_START)); then EXPECTED="light"; fi
json_bg() { python3 -c 'import json,sys,pathlib; d=json.loads(pathlib.Path(sys.argv[1]).read_text()); print(d.get("defs", {}).get("dreamBackground") or d.get("theme", {}).get("background") or "missing")' "$1" 2>/dev/null || printf 'missing'; }
gtk_mode() {
  v=$(grep -m1 '^gtk-application-prefer-dark-theme=' "${CONFIG_HOME}/gtk-3.0/settings.ini" 2>/dev/null | cut -d= -f2)
  if [[ "${v}" == "1" ]]; then printf dark; elif [[ "${v}" == "0" ]]; then printf light; else printf unknown; fi
}
starship_bg() { grep -m1 '^bg = ' "${CONFIG_HOME}/starship.toml" 2>/dev/null | sed 's/.*= "//;s/".*//'; }
file_mode() { if grep -qi 'Dreamcoder Light' "$1" 2>/dev/null; then printf light; elif grep -qiE 'Dreamcoder (Dark|Anthracite)' "$1" 2>/dev/null; then printf dark; else printf unknown; fi; }
# Classify a background by WCAG relative luminance instead of matching palette
# hexes, so any Dreamcoder palette (current or future) is recognised.
bg_mode() {
  local hex="${1#\#}"
  if [[ ! "${hex}" =~ ^[0-9a-fA-F]{6}$ ]]; then printf unknown; return; fi
  awk -v r=$((16#${hex:0:2})) -v g=$((16#${hex:2:2})) -v b=$((16#${hex:4:2})) '
    function lin(c) { c /= 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ^ 2.4 }
    BEGIN {
      l = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
      print (l < 0.2 ? "dark" : (l > 0.5 ? "light" : "unknown"))
    }'
}
check() {
  local name="$1" actual="$2"
  if [[ "${actual}" == "${EXPECTED}" ]]; then printf '✓ %s=%s\n' "${name}" "${actual}"; else
    printf '✗ %s=%s expected=%s\n' "${name}" "${actual}" "${EXPECTED}"
    return 1
  fi
}
printf 'Dreamcoder Status\n'
printf 'time=%s expected=%s window=light:%s-%s\n' "$(date '+%H:%M %Z')" "${EXPECTED}" "${LIGHT_START}" "${DARK_START}"
status=0
check ghostty "$(file_mode "${CONFIG_HOME}/ghostty/themes/dreamcoder")" || status=1
check kitty "$(file_mode "${CONFIG_HOME}/kitty/colors-dreamcoder.conf")" || status=1
check opencode "$(bg_mode "$(json_bg "${CONFIG_HOME}/opencode/themes/dreamcoder.json")")" || status=1
check repo_opencode "$(bg_mode "$(json_bg "${DREAMCODER_DOTS_DIR}/.opencode/themes/dreamcoder.json")")" || status=1
check starship "$(bg_mode "$(starship_bg)")" || status=1
check gtk "$(gtk_mode)" || status=1
exit "${status}"
