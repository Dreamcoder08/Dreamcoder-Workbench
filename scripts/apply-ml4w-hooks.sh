#!/usr/bin/env bash
# ============================================================================
# apply-ml4w-hooks.sh — (re)install Dreamcoder's hooks into ML4W
# ============================================================================
# Primary target: ML4W's wallpaper runner (~/.config/ml4w/scripts/ml4w-wallpaper,
# which receives the image as $IMAGE_PATH). ML4W 2.17 drives it directly from
# its Quickshell wallpaper selector and carousel; waypaper is not part of its
# install set,
# so waypaper's post_command is hooked only when that config exists.
#
# ML4W upgrades overwrite the runner, so re-run this script after every ML4W
# update. The runner hook sits between markers and is replaced on each run,
# never duplicated; the unmarked block older releases of this script appended
# is migrated to the marked form.
#
# Second target: ML4W's GTK theme listener
# (~/.config/ml4w/listeners/gtk-theme-switcher.sh). It watches
# ~/.config/gtk-3.0/settings.ini and, on every change (including Dreamcoder's
# own light/dark switch), runs Matugen over the wallpaper, which overwrites
# Dreamcoder's colour files, then reloads Quickshell, Waybar, GTK and swaync.
# A marked block after each Matugen call re-applies Dreamcoder colours
# synchronously through `dreamcoder sync`, so those reloads pick up Dreamcoder
# colours. The sync never writes settings.ini, so the listener cannot loop.
# The running listener already parsed the old body, so it is restarted through
# ML4W's listeners.sh whenever the file changes.
#
# Overrides: ML4W_WALLPAPER_SCRIPT, ML4W_WALLPAPER_VAR (older ML4W releases used
# ~/.config/hypr/scripts/wallpaper.sh with $used_wallpaper), WAYPAPER_CONFIG,
# ML4W_GTK_LISTENER, ML4W_LISTENERS_SCRIPT.
# ============================================================================
set -euo pipefail

ENV_LIB="${DREAMCODER_DOTS_DIR:-$(cd "$(dirname "$0")/.." && pwd)}/lib/env.sh"
if [[ ! -f "${ENV_LIB}" ]]; then
  printf '✗ Required library not found: %s\n' "${ENV_LIB}" >&2
  exit 1
fi
# shellcheck source=../lib/env.sh
source "${ENV_LIB}"
ensure_dots_dir
WAYPAPER_CONFIG="${WAYPAPER_CONFIG:-${HOME}/.config/waypaper/config.ini}"
ML4W_WALLPAPER_SCRIPT="${ML4W_WALLPAPER_SCRIPT:-${HOME}/.config/ml4w/scripts/ml4w-wallpaper}"
ML4W_WALLPAPER_VAR="${ML4W_WALLPAPER_VAR:-IMAGE_PATH}"
# It is embedded in the generated runner block as a variable name.
if [[ ! "${ML4W_WALLPAPER_VAR}" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
  printf '✗ ML4W_WALLPAPER_VAR is not a valid shell identifier: %s\n' "${ML4W_WALLPAPER_VAR}" >&2
  exit 1
fi
HOOK_SCRIPT="${DREAMCODER_DOTS_DIR}/scripts/wallpaper-hook.sh"
BEGIN_MARK='# >>> Dreamcoder wallpaper hook >>>'
END_MARK='# <<< Dreamcoder wallpaper hook <<<'
LEGACY_MARK='# Dreamcoder final wallpaper/theme sync'
ML4W_GTK_LISTENER="${ML4W_GTK_LISTENER:-${HOME}/.config/ml4w/listeners/gtk-theme-switcher.sh}"
ML4W_LISTENERS_SCRIPT="${ML4W_LISTENERS_SCRIPT:-${HOME}/.config/ml4w/listeners.sh}"
LISTENER_BEGIN_MARK='# >>> Dreamcoder listener hook >>>'
LISTENER_END_MARK='# <<< Dreamcoder listener hook <<<'
MATUGEN_CONFIG="${MATUGEN_CONFIG:-${HOME}/.config/matugen/config.toml}"
MATUGEN_OFF_PREFIX='#dreamcoder-off# '
ML4W_QS_WORKSPACES="${ML4W_QS_WORKSPACES:-${HOME}/.config/quickshell/StatusbarApp/WorkspacesModule.qml}"
ML4W_QS_OVERVIEW="${ML4W_QS_OVERVIEW:-${HOME}/.local/share/quickshell-overview/modules/overview/OverviewWidget.qml}"
SWAYNC_DIR="${SWAYNC_DIR:-${HOME}/.config/swaync}"
ML4W_APP_SWITCHER="${ML4W_APP_SWITCHER:-${HOME}/.local/share/hypr-app-switcher/modules/appswitcher/AppSwitcher.qml}"
# Assets ship next to this script, whatever DREAMCODER_DOTS_DIR points at.
HOOKS_REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
# Matugen templates whose output is a file Dreamcoder owns. swaync/colors.css is a symlink
# to waybar/colors.css, so its template lands on the same file. The colorsjson/ml4w_*
# templates are the Quickshell colour copies the theme sync writes (sync_ml4w_colors);
# primary/secondary/on_surface/on_primary are the single-colour files the app switcher
# reads (sync_ml4w_color_roles); quickshell_overview is the overview's palette
# (sync_quickshell_overview_colors); hyprtoolkit is Hyprland's dialog palette
# (sync_hyprtoolkit). kitty, btop, pywalfox, sequences and ohmyposh write outputs
# nothing reads (Dreamcoder themes kitty and btop; Zen has no pywalfox; starship
# replaced oh-my-posh), and the kitty/ohmyposh post hooks still had side effects.
DREAMCODER_MATUGEN_TEMPLATES="hyprland hyprland-lua waybar rofi swaync colorsjson ml4w_dotfiles_settings ml4w_dock ml4w_powermenu primary secondary on_surface on_primary quickshell_overview hyprtoolkit kitty btop pywalfox sequences ohmyposh"

# Print the runner without any Dreamcoder block (marked or legacy) and without
# trailing blank lines, so re-appending always yields the same bytes.
strip_runner_hook() {
  awk -v begin="${BEGIN_MARK}" -v end="${END_MARK}" -v legacy="${LEGACY_MARK}" '
    $0 == begin { skip = 1; next }
    skip && $0 == end { skip = 0; next }
    $0 == legacy { in_legacy = 1; next }
    in_legacy { if ($0 ~ /^fi[[:space:]]*$/) in_legacy = 0; next }
    skip { next }
    { lines[++n] = $0 }
    END {
      while (n > 0 && lines[n] ~ /^[[:space:]]*$/) n--
      for (i = 1; i <= n; i++) print lines[i]
    }
  ' "$1"
}

hook_ml4w_runner() {
  if [[ ! -f "${ML4W_WALLPAPER_SCRIPT}" ]]; then
    printf '⚠ ML4W wallpaper runner not found, skipped: %s\n' "${ML4W_WALLPAPER_SCRIPT}" >&2
    return 0
  fi
  # %q escapes every shell metacharacter: the path lands in generated shell source, where
  # a quote, $ or backtick inside double quotes would still expand or break out.
  local current desired hook_q
  hook_q="$(printf '%q' "${HOOK_SCRIPT}")"
  current="$(cat "${ML4W_WALLPAPER_SCRIPT}")"
  desired="$(strip_runner_hook "${ML4W_WALLPAPER_SCRIPT}")

${BEGIN_MARK}
# Managed by dreamcoder-dots scripts/apply-ml4w-hooks.sh; re-run it after ML4W upgrades.
if [[ -x ${hook_q} ]]; then
    ${hook_q} \"\$${ML4W_WALLPAPER_VAR}\"
fi
${END_MARK}"
  if [[ "${current}" == "${desired}" ]]; then
    printf '✓ ML4W wallpaper runner hook already current\n'
    return 0
  fi
  # Write through the path (no temp-file rename) so a symlinked runner stays a
  # symlink and keeps its executable mode.
  printf '%s\n' "${desired}" >"${ML4W_WALLPAPER_SCRIPT}"
  printf '✓ ML4W wallpaper runner hooked: %s\n' "${ML4W_WALLPAPER_SCRIPT}"
}

# Print the listener with a fresh Dreamcoder block after every Matugen call
# (existing blocks are dropped first, so re-running yields the same bytes).
# The sync mode is the branch's own `-m dark|light`; a Matugen call without
# one falls back to reading gtk-application-prefer-dark-theme at run time,
# because `dreamcoder sync` renders Dark when DREAMCODER_THEME_MODE is unset.
# Exits 3 when no Matugen call is found, leaving the decision to the caller.
# The awk program that inserts the Dreamcoder block after every Matugen call. Quoted heredoc:
# nothing in it is expanded by the shell. Reads the escaped dispatcher path from ENVIRON.
listener_awk_program() {
  cat <<'AWK'
    function trim(s) { sub(/^[[:space:]]+/, "", s); sub(/[[:space:]]+$/, "", s); return s }
    BEGIN { dispatcher = ENVIRON["DREAMCODER_DISPATCHER_Q"] }
    trim($0) == begin { skip = 1; next }
    skip && trim($0) == end { skip = 0; next }
    skip { next }
    {
      print
      if ($0 ~ /^[[:space:]]*[^#]*(\$MATUGEN_BIN|\$\{MATUGEN_BIN\}|(^|[[:space:]])matugen)[[:space:]]+image([[:space:]]|$)/) {
        found++
        match($0, /^[[:space:]]*/)
        pad = substr($0, 1, RLENGTH)
        print pad begin
        print pad "# Managed by dreamcoder-dots scripts/apply-ml4w-hooks.sh; re-run it after ML4W upgrades."
        print pad "# Matugen just rewrote the colour files from the wallpaper: restore Dreamcoder"
        print pad "# colours before the reloads below. The sync never writes gtk settings.ini."
        print pad "if [[ -x " dispatcher " ]]; then"
        if (match($0, /-m[[:space:]]+"?(dark|light)"?/)) {
          # The branch passes its mode to Matugen: reuse it verbatim.
          mode = substr($0, RSTART, RLENGTH)
          sub(/^-m[[:space:]]+"?/, "", mode)
          sub(/"$/, "", mode)
          print pad "    _dreamcoder_mode=" mode
        } else {
          print pad "    _dreamcoder_mode=light"
          print pad "    grep -Eq \"^gtk-application-prefer-dark-theme=(1|true)$\" \"${SETTINGS_FILE:-$HOME/.config/gtk-3.0/settings.ini}\" && _dreamcoder_mode=dark"
        }
        print pad "    mkdir -p \"$HOME/.cache/dreamcoder\""
        print pad "    DREAMCODER_THEME_MODE=\"$_dreamcoder_mode\" DREAMCODER_WRITE_REPO=0 timeout 120 " dispatcher " sync </dev/null >\"$HOME/.cache/dreamcoder/ml4w-listener-sync.log\" 2>&1 || true"
        print pad "fi"
        print pad end
      }
    }
    END { if (!found) exit 3 }
AWK
}

render_listener_hook() {
  DREAMCODER_DISPATCHER_Q="$(printf '%q' "${DREAMCODER_DOTS_DIR}/scripts/dreamcoder")" \
    awk -v begin="${LISTENER_BEGIN_MARK}" -v end="${LISTENER_END_MARK}" "$(listener_awk_program)" "$1"
}

hook_gtk_listener() {
  # The block bounds `dreamcoder sync` with timeout(1); without it a hung sync would
  # stall ML4W's listener, so leave the listener alone rather than hook it unbounded.
  if ! command -v timeout >/dev/null 2>&1; then
    printf '⚠ timeout(1) not found, GTK theme listener hook skipped\n' >&2
    return 0
  fi
  if [[ ! -f "${ML4W_GTK_LISTENER}" ]]; then
    printf '⚠ ML4W GTK theme listener not found, skipped: %s\n' "${ML4W_GTK_LISTENER}" >&2
    return 0
  fi
  local current desired rc=0
  current="$(cat "${ML4W_GTK_LISTENER}")"
  desired="$(render_listener_hook "${ML4W_GTK_LISTENER}")" || rc=$?
  if [[ "${rc}" -eq 3 ]]; then
    printf '⚠ no Matugen call found in the ML4W GTK theme listener, left untouched: %s\n' "${ML4W_GTK_LISTENER}" >&2
    return 0
  elif [[ "${rc}" -ne 0 ]]; then
    return "${rc}"
  fi
  if [[ "${current}" == "${desired}" ]]; then
    printf '✓ ML4W GTK theme listener hook already current\n'
    return 0
  fi
  # Write through the path, like the runner hook (keeps symlink and mode).
  printf '%s\n' "${desired}" >"${ML4W_GTK_LISTENER}"
  printf '✓ ML4W GTK theme listener hooked: %s\n' "${ML4W_GTK_LISTENER}"
  restart_gtk_listener
}

# The live listener keeps the body it parsed at start, so restart it through
# ML4W's own control script. Runs in the foreground (listeners.sh returns after
# ~1s) so the theme apply below never races a half-restarted listener; every
# stream is detached so the relaunched listener cannot hold the caller's pipes.
restart_gtk_listener() {
  if ! command -v timeout >/dev/null 2>&1; then
    printf '⚠ timeout(1) not found, restart the GTK theme listener manually: %s --restart gtk-theme-switcher\n' "${ML4W_LISTENERS_SCRIPT}" >&2
    return 0
  fi
  if [[ ! -x "${ML4W_LISTENERS_SCRIPT}" ]]; then
    printf '⚠ ML4W listeners.sh not found, restart the GTK theme listener manually: %s\n' "${ML4W_LISTENERS_SCRIPT}" >&2
    return 0
  fi
  if timeout 30 "${ML4W_LISTENERS_SCRIPT}" --restart gtk-theme-switcher </dev/null >/dev/null 2>&1; then
    printf '✓ ML4W GTK theme listener restarted\n'
  else
    printf '⚠ ML4W GTK theme listener restart failed; run: %s --restart gtk-theme-switcher\n' "${ML4W_LISTENERS_SCRIPT}" >&2
  fi
}

# Print the Matugen config with every Dreamcoder-owned template section commented out.
# Sections that are already disabled start with '#', so re-running changes nothing.
# To undo by hand: sed -i 's/^#dreamcoder-off# //' ~/.config/matugen/config.toml
disable_owned_templates() {
  awk -v owned="${DREAMCODER_MATUGEN_TEMPLATES}" -v prefix="${MATUGEN_OFF_PREFIX}" '
    BEGIN { n = split(owned, names, " "); for (i = 1; i <= n; i++) want["[templates." names[i] "]"] = 1 }
    # TOML allows whitespace before a table header, so match and trim it.
    /^[ \t]*\[/ { header = $0; gsub(/^[ \t]+|[ \t]+$/, "", header); off = (header in want) }
    off && $0 !~ /^[ \t]*(#|$)/ { print prefix $0; next }
    { print }
  ' "$1"
}

# Matugen rewrites the colour files Dreamcoder owns on every wallpaper or mode change,
# and restoring them afterwards is a race that can be lost. Disable those templates at
# the source. ML4W upgrades restore the stock file, so re-run this script afterwards.
hook_matugen_config() {
  if [[ ! -f "${MATUGEN_CONFIG}" ]]; then
    printf '⚠ Matugen config not found, skipped: %s\n' "${MATUGEN_CONFIG}" >&2
    return 0
  fi
  local current desired
  current="$(cat "${MATUGEN_CONFIG}")"
  desired="$(disable_owned_templates "${MATUGEN_CONFIG}")"
  if [[ "${current}" == "${desired}" ]]; then
    printf '✓ Matugen no longer writes Dreamcoder-owned colour files (already current)\n'
    return 0
  fi
  # Never leave Matugen with a config it cannot parse: without a validator, leave it alone.
  if ! python3 -c 'import tomllib' 2>/dev/null; then
    printf '⚠ python3 with tomllib is not available to validate the Matugen config, left untouched: %s\n' "${MATUGEN_CONFIG}" >&2
    return 0
  fi
  if ! printf '%s\n' "${desired}" | python3 -c 'import sys, tomllib; tomllib.loads(sys.stdin.read())' 2>/dev/null; then
    printf '⚠ patched Matugen config is not valid TOML, left untouched: %s\n' "${MATUGEN_CONFIG}" >&2
    return 0
  fi
  # Write through the path so a symlinked config stays a symlink.
  printf '%s\n' "${desired}" >"${MATUGEN_CONFIG}"
  printf '✓ Matugen templates for Dreamcoder-owned files disabled: %s\n' "${MATUGEN_CONFIG}"
}

# Replace one upstream opacity expression, at the end of its line, with the
# Dreamcoder value. Idempotent; an unknown file shape is left untouched with a
# warning, a missing file is skipped. Writes through the path so an ML4W profile
# symlink stays a symlink.
#   raise_qml_opacity <file> <label> <upstream> <dreamcoder> <done message>
raise_qml_opacity() {
  local file="${1}" label="${2}" upstream="${3}" dreamcoder="${4}" done_message="${5}"
  if [[ ! -f "${file}" ]]; then
    printf '✓ Quickshell %s module absent, skipped\n' "${label}"
    return 0
  fi
  if grep -qF "${dreamcoder}" "${file}"; then
    printf '✓ Quickshell %s already current\n' "${label}"
    return 0
  fi
  if ! grep -qF "${upstream}" "${file}"; then
    printf '⚠ Quickshell %s not found, left untouched: %s\n' "${label}" "${file}" >&2
    return 0
  fi
  local updated
  updated="$(UPSTREAM="${upstream}" DREAMCODER="${dreamcoder}" awk '
    { i = index($0, ENVIRON["UPSTREAM"]) }
    i && substr($0, i + length(ENVIRON["UPSTREAM"])) ~ /^[ \t]*$/ {
      $0 = substr($0, 1, i - 1) ENVIRON["DREAMCODER"]
    }
    { print }
  ' "${file}")"
  printf '%s\n' "${updated}" >"${file}"
  printf '✓ %s: %s\n' "${done_message}" "${file}"
}

# ML4W dims empty workspaces to 45% opacity: their numbers then sit at 2.9:1 on
# Dreamcoder Light, below WCAG AA (4.5:1). 70% clears AA in both modes (6.2:1
# Light, 8.1:1 Dark) and still reads dimmer than the occupied workspaces. The
# module ships with ML4W, so upgrades restore 45%; re-run this script then.
hook_qs_workspaces() {
  raise_qml_opacity "${ML4W_QS_WORKSPACES}" "empty workspace opacity" \
    'containsMouse) ? 1 : 0.45' \
    'containsMouse) ? 1 : 0.7 // Dreamcoder: WCAG AA, see apply-ml4w-hooks.sh' \
    'Quickshell empty workspaces raised to 70% opacity'
}

# The overview (SUPER+Tab) draws each empty workspace's number at 20% of
# colOnLayer1: 1.5:1 on Dreamcoder. 60% clears the 3:1 large-text minimum in
# both modes (4.7:1 Dark, 3.8:1 Light) and still reads as a watermark behind
# window previews. quickshell-overview updates restore 20%; re-run this script.
hook_qs_overview() {
  raise_qml_opacity "${ML4W_QS_OVERVIEW}" "overview workspace numbers" \
    'transparentize(Appearance.colors.colOnLayer1, 0.8)' \
    'transparentize(Appearance.colors.colOnLayer1, 0.4) // Dreamcoder: WCAG 3:1, see apply-ml4w-hooks.sh' \
    'Quickshell overview workspace numbers raised to 60% opacity'
}

# ML4W's swaync themes hardcode black/white text and plates and the accent glow,
# so notifications ignore the mode. dreamcoder.css (named colours only) is
# installed next to style.css and imported after the theme, so its rules win.
# ML4W rewrites style.css when the swaync theme changes; re-run this script then.
hook_swaync_overrides() {
  local style="${SWAYNC_DIR}/style.css" import='@import "dreamcoder.css";'
  if [[ ! -d "${SWAYNC_DIR}" ]]; then
    printf '✓ swaync config absent, skipped\n'
    return 0
  fi
  local asset="${HOOKS_REPO_DIR}/ml4w_assets/swaync/dreamcoder.css"
  if ! cmp -s "${asset}" "${SWAYNC_DIR}/dreamcoder.css"; then
    cp "${asset}" "${SWAYNC_DIR}/dreamcoder.css"
    printf '✓ swaync Dreamcoder overrides installed: %s\n' "${SWAYNC_DIR}/dreamcoder.css"
  fi
  if [[ ! -f "${style}" ]]; then
    printf '✓ swaync style.css absent (default theme), overrides not imported\n'
    return 0
  fi
  if grep -qxF "${import}" "${style}"; then
    printf '✓ swaync overrides already imported\n'
    return 0
  fi
  # An @import after a rule is invalid CSS: only append to an imports-only file.
  if grep -vqE '^[[:space:]]*(@import[[:space:]].*;)?[[:space:]]*$' "${style}"; then
    printf '⚠ swaync style.css has rules, overrides not imported: %s\n' "${style}" >&2
    return 0
  fi
  printf '%s\n' "${import}" >>"${style}"
  printf '✓ swaync overrides imported after the theme: %s\n' "${style}"
}

# The ALT+Tab switcher hardcodes a warm-black panel and white overlays; only its
# accent followed the theme. The patch reads surface/text from colors.json.
# Switcher updates restore upstream; re-run this script then.
hook_app_switcher() {
  python3 "${HOOKS_REPO_DIR}/scripts/patch-app-switcher-colors.py" "${ML4W_APP_SWITCHER}"
}

hook_waypaper() {
  if [[ ! -f "${WAYPAPER_CONFIG}" ]]; then
    printf '✓ waypaper config absent (not used by ML4W 2.17), skipped\n'
    return 0
  fi
  if grep -q 'wallpaper-hook.sh' "${WAYPAPER_CONFIG}"; then
    printf '✓ waypaper post_command hook already present\n'
    return 0
  fi
  # awk with ENVIRON instead of sed: the hook text carries the script path and `2>&1`, and a
  # sed replacement would mangle `&`, the delimiter and backslashes.
  local hook updated
  hook="$(printf '%q' "${HOOK_SCRIPT}") \"\$wallpaper\" > /dev/null 2>&1"
  updated="$(DREAMCODER_WAYPAPER_HOOK="${hook}" awk '
    /^post_command = / { print $0 "; " ENVIRON["DREAMCODER_WAYPAPER_HOOK"]; next }
    { print }
  ' "${WAYPAPER_CONFIG}")"
  # Write through the path so a symlinked config stays a symlink.
  printf '%s\n' "${updated}" >"${WAYPAPER_CONFIG}"
  printf '✓ waypaper post_command hooked: %s\n' "${WAYPAPER_CONFIG}"
}

hook_ml4w_runner
hook_gtk_listener
hook_matugen_config
hook_waypaper
hook_qs_workspaces
hook_qs_overview
hook_swaync_overrides
hook_app_switcher

"${DREAMCODER_DOTS_DIR}/scripts/theme-auto.sh"
printf '✓ Dreamcoder ML4W hooks applied\n'
