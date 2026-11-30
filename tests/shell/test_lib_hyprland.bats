#!/usr/bin/env bats
# ============================================================================
# Tests for lib/hyprland.sh
# ============================================================================

setup() {
    TEST_HOME="$(mktemp -d)"
    mkdir -p "${TEST_HOME}/.config/waybar" "${TEST_HOME}/bin"
    # Fake launcher that leaves a long-lived background child, like waybar.
    cat >"${TEST_HOME}/.config/waybar/launch.sh" <<'SH'
#!/usr/bin/env bash
sleep 30 &
echo $! >"${HOME}/bar.pid"
echo launched
SH
    chmod +x "${TEST_HOME}/.config/waybar/launch.sh"
    printf '#!/bin/sh\nexit 0\n' >"${TEST_HOME}/bin/pkill"
    chmod +x "${TEST_HOME}/bin/pkill"
}

teardown() {
    [[ -f "${TEST_HOME}/bar.pid" ]] && kill "$(cat "${TEST_HOME}/bar.pid")" 2>/dev/null || true
    rm -rf "${TEST_HOME}"
}

@test "restart_waybar never hands its stdout to the relaunched bar" {
    # A caller capturing output (theme apply under Python/systemd) must not
    # block until the bar exits because the bar inherited the capture pipe.
    run timeout 10 bash -c '
        export HOME="'"${TEST_HOME}"'" PATH="'"${TEST_HOME}"'/bin:${PATH}"
        source lib/checks.sh; source lib/hyprland.sh
        is_gui_session() { return 0; }
        out="$(restart_waybar)"; echo "done:${out}"'
    [ "$status" -eq 0 ]
    [ "$output" = "done:" ]
}

fake_swaync_client() {
    printf '#!/bin/sh\necho "$@" >>"${HOME}/swaync.calls"\n' >"${TEST_HOME}/bin/swaync-client"
    chmod +x "${TEST_HOME}/bin/swaync-client"
}

@test "reload_swaync reloads the notification center CSS in a GUI session" {
    fake_swaync_client
    run timeout 10 bash -c '
        export HOME="'"${TEST_HOME}"'" PATH="'"${TEST_HOME}"'/bin:${PATH}"
        source lib/checks.sh; source lib/hyprland.sh
        is_gui_session() { return 0; }
        reload_swaync'
    [ "$status" -eq 0 ]
    [ "$(cat "${TEST_HOME}/swaync.calls")" = "--reload-css" ]
}

@test "reload_swaync is a no-op outside a GUI session" {
    fake_swaync_client
    run timeout 10 bash -c '
        export HOME="'"${TEST_HOME}"'" PATH="'"${TEST_HOME}"'/bin:${PATH}"
        source lib/checks.sh; source lib/hyprland.sh
        is_gui_session() { return 1; }
        reload_swaync'
    [ "$status" -eq 0 ]
    [ ! -e "${TEST_HOME}/swaync.calls" ]
}

fake_qs() {
    printf '#!/bin/sh\necho "$@" >>"${HOME}/qs.calls"\n' >"${TEST_HOME}/bin/qs"
    chmod +x "${TEST_HOME}/bin/qs"
}

@test "reload_quickshell_theme reloads the shell, settings app and overview colours" {
    fake_qs
    run timeout 10 bash -c '
        export HOME="'"${TEST_HOME}"'" PATH="'"${TEST_HOME}"'/bin:${PATH}"
        source lib/checks.sh; source lib/hyprland.sh
        is_gui_session() { return 0; }
        reload_quickshell_theme'
    [ "$status" -eq 0 ]
    [ "$(cat "${TEST_HOME}/qs.calls")" = "$(printf '%s\n' \
        'ipc call theme-manager reload' \
        "-p ${TEST_HOME}/.local/share/ml4w-dotfiles-settings/quickshell ipc call theme-manager reload" \
        "-p ${TEST_HOME}/.local/share/quickshell-overview ipc call overview reload")" ]
}

@test "reload_quickshell_theme is a no-op outside a GUI session" {
    fake_qs
    run timeout 10 bash -c '
        export HOME="'"${TEST_HOME}"'" PATH="'"${TEST_HOME}"'/bin:${PATH}"
        source lib/checks.sh; source lib/hyprland.sh
        is_gui_session() { return 1; }
        reload_quickshell_theme'
    [ "$status" -eq 0 ]
    [ ! -e "${TEST_HOME}/qs.calls" ]
}

@test "reload_quickshell_theme tolerates a shell that is not running" {
    printf '#!/bin/sh\nexit 1\n' >"${TEST_HOME}/bin/qs"
    chmod +x "${TEST_HOME}/bin/qs"
    run timeout 10 bash -c '
        export HOME="'"${TEST_HOME}"'" PATH="'"${TEST_HOME}"'/bin:${PATH}"
        source lib/checks.sh; source lib/hyprland.sh
        is_gui_session() { return 0; }
        reload_quickshell_theme'
    [ "$status" -eq 0 ]
}
