#!/usr/bin/env bash
set -euo pipefail

DREAMCODER_DOTS_DIR="${DREAMCODER_DOTS_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
export DREAMCODER_DOTS_DIR
for _lib in logging env checks hyprland; do
  if [[ -f "${DREAMCODER_DOTS_DIR}/lib/${_lib}.sh" ]]; then
    # shellcheck source=/dev/null
    source "${DREAMCODER_DOTS_DIR}/lib/${_lib}.sh"
  else
    printf '✗ apply-theme-mode: missing required library %s\n' "${DREAMCODER_DOTS_DIR}/lib/${_lib}.sh" >&2
    exit 1
  fi
done
unset _lib

# Live config locations follow the XDG base directories.
CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
DATA_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}"
[[ -f "${DREAMCODER_DOTS_DIR}/lib/waybar.sh" ]] && source "${DREAMCODER_DOTS_DIR}/lib/waybar.sh"

ensure_dots_dir

# Define cache dirs — these are set in dreamcoder-env.sh but that file is NOT
# sourced here (its callers exec this script in a fresh process).
CACHE_HOME="${XDG_CACHE_HOME:-${HOME}/.cache}"
ML4W_CACHE_DIR="${ML4W_CACHE_DIR:-${CACHE_HOME}/ml4w/hyprland-dotfiles}"

MODE="${1:-light}"
WALLPAPER="${2:-${DREAMCODER_WALLPAPER:-}}"
ML4W_WALLPAPER="${ML4W_CACHE_DIR}/current_wallpaper"
[[ "${MODE}" == "light" || "${MODE}" == "dark" ]] || {
  printf 'Invalid mode: %s\n' "${MODE}" >&2
  exit 1
}
if [[ -z "${WALLPAPER}" && -f "${ML4W_WALLPAPER}" ]]; then WALLPAPER="$(cat "${ML4W_WALLPAPER}")"; fi

CURSOR_CLI_ENV="${CACHE_HOME:-${HOME}/.cache}/dreamcoder/cursor-cli.env"
case "${MODE}" in
light) CLI_COLORFGBG="0;15" ;;
dark) CLI_COLORFGBG="15;0" ;;
esac
mkdir -p "$(dirname "${CURSOR_CLI_ENV}")"
# Bounded preparation + settings persistence (control path). Runs only
# when this script is the entry point (theme-auto / manual). When
# invoked by the control transaction (DREAMCODER_SYNC_DONE=1),
# preparation, validation, and settings persistence already succeeded;
# this script is then purely the post-validation system/reload adapter
# (design §7/§8): system mode, symlink flips, and reloads run only
# after preparation and settings persistence succeed.
if [[ "${DREAMCODER_SYNC_DONE:-0}" != "1" ]]; then
  DREAMCODER_SYNC_DONE=1 \
    DREAMCODER_THEME_MODE="${MODE}" \
    DREAMCODER_WALLPAPER="${WALLPAPER}" \
    PYTHONPATH="${DREAMCODER_DOTS_DIR}/src${PYTHONPATH:+:${PYTHONPATH}}" \
    python3 -m dreamcoder_theme.control theme apply "${MODE}" --json >/dev/null
fi
printf 'export COLORFGBG="%s"\nexport DREAMCODER_THEME_MODE="%s"\nexport COLORTERM="truecolor"\nexport FORCE_COLOR="3"\nexport CLICOLOR_FORCE="1"\nunset NO_COLOR\n' "${CLI_COLORFGBG}" "${MODE}" >"${CURSOR_CLI_ENV}"

"${DREAMCODER_DOTS_DIR}/scripts/apply-system-mode.sh" "${MODE}"
if [[ -n "${WALLPAPER}" && -f "${WALLPAPER}" ]] && optional_command matugen; then
  if is_gui_session; then
    timeout 10 matugen image "${WALLPAPER}" -m "${MODE}" >/dev/null 2>&1 || true
  fi
fi
# --- Waybar: flip colors.css symlink to mode-specific variant BEFORE sync ---
# This ensures the Python sync writes to the correct variant file
# instead of overwriting the wrong one through a stale symlink.
WAYBAR_COLORS="${CONFIG_HOME}/waybar/colors.css"
if [[ -L "${WAYBAR_COLORS}" ]]; then
  ln -sf "colors-${MODE}.css" "${WAYBAR_COLORS}"
fi
# --- Rofi: same treatment for colors.rasi symlink ---
ROFI_COLORS="${CONFIG_HOME}/rofi/colors.rasi"
if [[ -L "${ROFI_COLORS}" ]]; then
  ln -sf "colors-${MODE}.rasi" "${ROFI_COLORS}"
fi
# --- Hyprland: flip colors.lua and colors.conf symlinks ---
HYPR_LUA="${CONFIG_HOME}/hypr/colors.lua"
HYPR_CONF="${CONFIG_HOME}/hypr/colors.conf"
if [[ -L "${HYPR_LUA}" ]]; then
  ln -sf "colors-${MODE}.lua" "${HYPR_LUA}"
fi
if [[ -L "${HYPR_CONF}" ]]; then
  ln -sf "colors-${MODE}.conf" "${HYPR_CONF}"
fi
# Hyprland's dreamcoder-colors.lua is written by the sync with the active mode
# (sync_hypr_dreamcoder_colors); the per-mode copies it used to point at were
# never regenerated.
# --- Kitty: flip legacy colors-dreamcoder.conf / dreamcoder-ui.conf symlinks ---
# The sync now writes both as regular generated files, so this only acts on a
# leftover symlink (it keeps the sync from writing through it into the wrong
# variant file).
KITTY_DIR="${CONFIG_HOME}/kitty"
if [[ -d "${KITTY_DIR}" ]]; then
  for _link in colors-dreamcoder.conf dreamcoder-ui.conf; do
    _target="${KITTY_DIR}/${_link}"
    if [[ -L "${_target}" ]]; then
      ln -sf "${_link%.conf}-${MODE}.conf" "${_target}"
    fi
  done
fi
# Ghostty selects the stable `theme = dreamcoder` alias; the sync rewrote the
# generated themes/dreamcoder with this mode's palette. No flipping needed.
# Pi and Gentle Shell stable themes/settings were committed by Python above.
# Do not repoint their active files to repository variants after generation.
printf '  Pi / Gentle Shell theme switched to %s mode\n' "${MODE}"

# The Python preparation + validation + settings persistence + commit ran
# above (or, when invoked by the control transaction, in that caller). This
# section is purely the post-validation system/reload surface.
signal_kitty
# Refresh the Waybar accent override before Waybar restarts; machines without
# the ML4W selector must not break the mode switch.
install_waybar_override "${DREAMCODER_DOTS_DIR}" || true
restart_waybar
# swaync's colors.css links into Waybar's colours, which now point at MODE.
reload_swaync
# The Quickshell apps re-read the colors.json the sync just rewrote.
reload_quickshell_theme

# --- tmux integration: propagate theme to running sessions ---
KANAGAWA_DIR="${HOME}/.tmux/plugins/tmux-kanagawa"
if command -v tmux >/dev/null 2>&1; then
  # Start a headless server if none exists so options persist for new sessions
  if ! tmux list-sessions &>/dev/null 2>&1; then
    tmux start-server 2>/dev/null || true
    sleep 0.1
  fi
  # Update global environment so NEW panes/windows inherit the right vars
  tmux set-environment -g DREAMCODER_THEME_MODE "${MODE}" 2>/dev/null || true
  # Drop the retired render-profile variable from long-lived servers.
  tmux set-environment -gu DREAMCODER_THEME_PROFILE 2>/dev/null || true
  tmux set-environment -g COLORFGBG "${CLI_COLORFGBG}" 2>/dev/null || true

  # Switch tmux-kanagawa theme variant to match the Dreamcoder mode
  # SOURCE OF TRUTH: colors MUST match DreamcoderThemes/dreamcoder/tokens.json
  # When updating tokens, update BOTH light AND dark sections here.
  if [[ -d "${KANAGAWA_DIR}" ]]; then
    case "${MODE}" in
    light)
      KANAGAWA_VARIANT="lotus"
      # Dreamcoder Light palette — source: tokens.json modes.light.{text,accent,error,...}
      tmux set-option -g @ukiyo-color-text "#1c1611" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-bg-bar "#eadfcf" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-bg-pane "#f5ede2" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-info "#08557e" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-notice "#af4318" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-accent "#8c4d04" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-muted "#3d352c" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-error "#902822" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-alert "#724800" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-highlight "#00616a" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-selection "#d5c1a9" 2>/dev/null || true
      # Restore default plugin color order (fg=bg_pane claro sobre bg=color)
      tmux set-option -gu "@ukiyo-git-colors" 2>/dev/null || true
      tmux set-option -gu "@ukiyo-cpu-usage-colors" 2>/dev/null || true
      tmux set-option -gu "@ukiyo-ram-usage-colors" 2>/dev/null || true
      ;;
    dark)
      KANAGAWA_VARIANT="dragon"
      # Dreamcoder Dark palette — source: tokens.json modes.dark.{text,accent,error,...}
      tmux set-option -g @ukiyo-color-text "#E6E6E6" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-bg-bar "#0D0D0F" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-bg-pane "#0B0B0B" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-accent "#A5B4FC" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-info "#7DD3FC" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-notice "#C7C7C7" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-muted "#C7C7C7" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-error "#FB8585" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-alert "#FBBF24" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-highlight "#3B82F6" 2>/dev/null || true
      tmux set-option -g @ukiyo-color-selection "#3A3A3A" 2>/dev/null || true
      # Swap plugin color order: fg=bg_bar (oscuro) sobre bg=color vibrante
      tmux set-option -g @ukiyo-git-colors "accent bg_bar" 2>/dev/null || true
      tmux set-option -g @ukiyo-cpu-usage-colors "notice bg_bar" 2>/dev/null || true
      tmux set-option -g @ukiyo-ram-usage-colors "info bg_bar" 2>/dev/null || true
      ;;
    esac
    tmux set-option -g @ukiyo-theme "kanagawa/${KANAGAWA_VARIANT}" 2>/dev/null || true
    # Reload plugin to apply new theme colors immediately
    bash "${KANAGAWA_DIR}/ukiyo.tmux" 2>/dev/null || true
  fi

  # Source standalone tmux theme (pane borders, mode, bell colors)
  # When kanagawa is active, skip status-bar lines to preserve kanagawa layout
  TMUX_THEME="${CONFIG_HOME}/tmux/tmux-dreamcoder.conf"
  if [[ -f "${TMUX_THEME}" && ! -d "${KANAGAWA_DIR}" ]]; then
    tmux source-file "${TMUX_THEME}" 2>/dev/null || true
  elif [[ -f "${TMUX_THEME}" && -d "${KANAGAWA_DIR}" ]]; then
    # Kanagawa active: only source color lines, skip status-bar layout
    grep -vE '^(set -g status-(left|right|position|interval|justify)|setw -g window-status-(format|current-format|separator))' \
      "${TMUX_THEME}" | tmux source-file /dev/stdin 2>/dev/null || true
  fi

  printf '  tmux environment and theme updated for %s mode\n' "${MODE}"
fi
# --- /tmux integration ---

# --- Herdr: switch config symlink + reload ---
HERDR_SCRIPT="${DREAMCODER_DOTS_DIR}/scripts/herdr-theme-switch.sh"
if [[ -f "${HERDR_SCRIPT}" ]]; then
  bash "${HERDR_SCRIPT}" "${MODE}"
fi
# --- /Herdr ---

printf '✓ Dreamcoder %s mode applied\n' "${MODE}"

# --- Post-sync: fix any stale symlinks ---
# Waybar colors.css, Rofi colors.rasi, and Hyprland colors.lua/colors.conf
# are written by the activation transaction (which owns the bridge symlink
# selection before commit). Only Dunst needs a symlink check since its
# config is a plain file in the repo.
DOTS_DIR="${DREAMCODER_DOTS_DIR}"
DUNST_CONF="${CONFIG_HOME}/dunst/dreamcoder-dunst.conf"
WARP_THEME="${DATA_HOME}/warp-terminal/themes/Dreamcoder.yaml"
WARP_VARIANT="${DOTS_DIR}/DreamcoderWarp/.local/share/warp-terminal/themes/Dreamcoder-${MODE^}.yaml"

if [[ -L "${DUNST_CONF}" ]]; then
  target=$(readlink "${DUNST_CONF}")
  case "${target}" in
  *dunst-dreamcoder-dark.conf | *dunst-dreamcoder-light.conf)
    ln -sf "${DOTS_DIR}/DreamcoderThemes/dreamcoder/dunst-dreamcoder.conf" "${DUNST_CONF}"
    ;;
  esac
fi

# Warp: flip active theme symlink to variant-specific artifact
if [[ -f "${WARP_VARIANT}" && -d "$(dirname "${WARP_THEME}")" ]]; then
  ln -sf "${WARP_VARIANT}" "${WARP_THEME}"
fi

# Btop: the sync writes themes/dreamcoder.theme with the active mode
# (sync_btop_live_theme); the per-mode copies it used to point at were never
# regenerated.
BTOP_THEME="${CONFIG_HOME}/btop/themes/dreamcoder.theme"
# btop.conf is ML4W-owned and upgrades reset color_theme (to "matugen"), so
# re-select the Dreamcoder theme on every apply; a no-op when already set.
BTOP_CONF="${CONFIG_HOME}/btop/btop.conf"
if [[ -f "${BTOP_THEME}" && -f "${BTOP_CONF}" ]] && ! grep -q '^color_theme = "dreamcoder"$' "${BTOP_CONF}"; then
  sed -i 's/^color_theme = .*/color_theme = "dreamcoder"/' "${BTOP_CONF}"
fi

# Zellij: config.kdl selects the stable theme name; the generated
# themes/dreamcoder.kdl carries the mode. Only migrate a legacy selector, so a
# mode flip never rewrites the tracked config.
ZELLIJ_CONF="${CONFIG_HOME}/zellij/config.kdl"
if [[ -f "${ZELLIJ_CONF}" ]] && ! grep -q '^theme "dreamcoder"$' "${ZELLIJ_CONF}"; then
  sed -i 's/^theme ".*"/theme "dreamcoder"/' "${ZELLIJ_CONF}"
fi

# Delta: flip git diff theme symlink to variant-specific artifact
DELTA_LINK="${CONFIG_HOME}/git/delta-dreamcoder.gitconfig"
DELTA_VARIANT="${DOTS_DIR}/DreamcoderThemes/dreamcoder/delta-dreamcoder-${MODE}.gitconfig"
if [[ -f "${DELTA_VARIANT}" && -d "$(dirname "${DELTA_LINK}")" ]]; then
  ln -sf "${DELTA_VARIANT}" "${DELTA_LINK}"
fi

# Lazygit: flip live config symlink to variant-specific artifact.
# The live ~/.config/lazygit/config.yml must point at the current variant
# (config.<variant>.yml) exactly like the Delta/btop selectors above; the
# repo keeps the generated active config.yml (mode-tracking) for COPY-style
# installs. ln -sf replaces the link atomically.
LAZYGIT_LINK="${CONFIG_HOME}/lazygit/config.yml"
LAZYGIT_VARIANT="${DOTS_DIR}/DreamcoderLazygit/.config/lazygit/config.${MODE}.yml"
if [[ -f "${LAZYGIT_VARIANT}" && -d "$(dirname "${LAZYGIT_LINK}")" ]]; then
  ln -sf "${LAZYGIT_VARIANT}" "${LAZYGIT_LINK}"
fi
