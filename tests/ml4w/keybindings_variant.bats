# ============================================================================
# BATS tests: ml4w_assets/hypr/conf/keybindings/dreamcoder.lua
# ============================================================================
# The curated variant tracks upstream ML4W default.lua (tag 2.17.1) minus the
# binds the machine profile owns. These checks keep it aligned with the 2.17.1
# layout and free of collisions with the profile.

load '../helpers/setup'
bats_require_minimum_version 1.5.0

variant() { printf '%s' "${DREAMCODER_DOTS_DIR}/ml4w_assets/hypr/conf/keybindings/dreamcoder.lua"; }
profile() { printf '%s' "${DREAMCODER_DOTS_DIR}/DreamcoderProfiles/dreamcoder/asus-vivobook15.json"; }

@test "keybindings variant: parses as Lua" {
  command -v luac >/dev/null || skip "luac not installed"
  run luac -p "$(variant)"
  [ "$status" -eq 0 ]
}

capture_command() {
  run --separate-stderr lua "${DREAMCODER_DOTS_DIR}/tests/fixtures/ml4w/capture-keybindings.lua" "$(variant)" "$1"
  [ "$status" -eq 0 ]
  [ -z "$stderr" ]
}

@test "keybindings variant: SUPER+CTRL+P uses the standalone power menu" {
  capture_command 'SUPER + CTRL + P'
  [ "$output" = 'ml4w-powermenu toggle' ]
}

@test "keybindings variant: SUPER+W opens the 2.17 wallpaper carousel" {
  capture_command 'SUPER + W'
  [ "$output" = '~/.config/ml4w/scripts/ml4w-wallpaper-app --carousel' ]
}

@test "keybindings variant: SUPER+SHIFT+ALT+S copies an instant area screenshot (2.17.1)" {
  capture_command 'SUPER + SHIFT + ALT + S'
  [ "$output" = '~/.config/hypr/scripts/screenshot.sh --instant-area-copy' ]
  capture_command 'SUPER + ALT + S'
  [ "$output" = '~/.config/hypr/scripts/screenshot.sh --instant-area' ]
}

@test "keybindings variant: SUPER+CTRL+RETURN uses the supported launcher entry point" {
  capture_command 'SUPER + CTRL + RETURN'
  [ "$output" = '~/.config/ml4w/scripts/ml4w-launcher' ]
}

@test "keybindings variant: preserves supported Waybar and statusbar commands" {
  capture_command 'SUPER + CTRL + T'
  [ "$output" = '~/.config/waybar/themeswitcher.sh' ]
  capture_command 'SUPER + CTRL + B'
  [ "$output" = '~/.config/ml4w/scripts/ml4w-toggle-statusbar' ]
}

@test "keybindings variant: SUPER+Tab opens the 2.17 overview location" {
  run grep -F 'qs -p ~/.local/share/quickshell-overview ipc call overview toggle' "$(variant)"
  [ "$status" -eq 0 ]
  run grep -F '.config/quickshell/overview' "$(variant)"
  [ "$status" -ne 0 ]
}

@test "keybindings variant: ports the 2.17 Hypr App Switcher" {
  capture_command 'ALT + Tab'
  [ "$output" = 'qs -p ~/.local/share/hypr-app-switcher ipc call app-switcher next' ]
  capture_command 'ALT + SHIFT + Tab'
  [ "$output" = 'qs -p ~/.local/share/hypr-app-switcher ipc call app-switcher prev' ]
}

@test "keybindings variant: scroll binds use the 2.17 200 ms throttle" {
  run grep -F 'pass_mouse_when_bound = false' "$(variant)"
  [ "$status" -eq 0 ]
  run grep -F 'scroll_event_delay = 1' "$(variant)"
  [ "$status" -eq 0 ]
  run grep -F 'timeout = 200' "$(variant)"
  [ "$status" -eq 0 ]
  run grep -F 'throttled_scroll(hl.dsp.focus({ workspace = "e+1" }))' "$(variant)"
  [ "$status" -eq 0 ]
  run grep -F 'throttled_scroll(hl.dsp.focus({ workspace = "e-1" }))' "$(variant)"
  [ "$status" -eq 0 ]
}

@test "keybindings variant: ports the autohide toggles" {
  run grep -F '" + ALT + B", hl.dsp.exec_cmd("~/.config/ml4w/scripts/ml4w-toggle-statusbar-autohide")' "$(variant)"
  [ "$status" -eq 0 ]
  run grep -F '" + ALT + D", hl.dsp.exec_cmd("~/.config/ml4w/scripts/ml4w-toggle-dock-autohide")' "$(variant)"
  [ "$status" -eq 0 ]
}


@test "keybindings variant: no mainMod bind collides with the profile" {
  command -v jq >/dev/null || skip "jq not installed"
  # Profile combos, normalised to "MOD+MOD+KEY" in upper case.
  jq -r '.keybindings.bindings[] | select((.mouse // false) | not)
         | ((.mods // []) + [.key]) | join("+") | ascii_upcase' "$(profile)" \
    | sort -u >"${BATS_TEST_TMPDIR}/profile"
  # Static variant combos: hl.bind(mainMod .. " + X + Y", ...).
  grep -oE 'hl\.bind\(mainMod \.\. " \+ [^"]+"' "$(variant)" \
    | sed -E 's/.*" \+ ([^"]+)"/SUPER + \1/; s/ \+ /+/g' | tr '[:lower:]' '[:upper:]' \
    | sort -u >"${BATS_TEST_TMPDIR}/variant"
  run comm -12 "${BATS_TEST_TMPDIR}/profile" "${BATS_TEST_TMPDIR}/variant"
  [ "$status" -eq 0 ]
  [ -z "$output" ]
}

@test "keybindings variant: keyboard resize uses SUPER + CTRL + arrows, leaving SUPER + SHIFT + arrows to the profile's move-window" {
  for dir in right left down up; do
    run grep -F "mainMod .. \" + CTRL + ${dir}\", hl.dsp.window.resize(" "$(variant)"
    [ "$status" -eq 0 ]
    run grep -F "mainMod .. \" + SHIFT + ${dir}\"" "$(variant)"
    [ "$status" -ne 0 ]
  done
}

@test "keybindings variant: repeating binds keep their description in the options table" {
  # hl.bind takes three arguments; a fourth table is silently dropped.
  run grep -F '{ repeating = true }, {' "$(variant)"
  [ "$status" -ne 0 ]
  run bash -c "grep -F 'window.resize' \"\$1\" | grep -cF 'repeating = true, description = '" _ "$(variant)"
  [ "$output" -eq 4 ]
}
