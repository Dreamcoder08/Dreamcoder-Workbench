#!/usr/bin/env bats
# Tests for scripts/install-sddm-theme.sh (Dreamcoder SDDM login screen).

setup() {
    REPO="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    SANDBOX="$(mktemp -d)"
    export SDDM_THEMES_DIR="${SANDBOX}/themes"
    export SDDM_CONF="${SANDBOX}/sddm.conf"
    export AS_ROOT=""
    BASE="${SDDM_THEMES_DIR}/sddm-astronaut-theme"
    mkdir -p "${BASE}/Components" "${BASE}/Assets" "${BASE}/Fonts"
    printf 'import QtQuick\n' >"${BASE}/Main.qml"
    printf '[Autologin]\nUser=\n\n[Theme]\nCurrent=sddm-astronaut-theme\nCursorTheme=breeze\n' >"${SDDM_CONF}"
    THEME="${SDDM_THEMES_DIR}/dreamcoder"
}

teardown() {
    rm -rf "${SANDBOX}"
}

install_theme() {
    run bash "${REPO}/scripts/install-sddm-theme.sh" "$@"
}

@test "install: renders the Dreamcoder config next to the upstream QML" {
    install_theme
    [ "$status" -eq 0 ]
    grep -q '^BackgroundColor="#000000"$' "${THEME}/theme.conf"
    grep -q '^ConfigFile=theme.conf$' "${THEME}/metadata.desktop"
    [ "$(readlink "${THEME}/Main.qml")" = "${BASE}/Main.qml" ]
    [ -d "${THEME}/Components" ]
}

@test "install: --mode light renders the Light palette" {
    install_theme --mode light
    [ "$status" -eq 0 ]
    grep -qi '^BackgroundColor="#f9f6f2"$' "${THEME}/theme.conf"
}

@test "install: selects the theme and keeps the rest of sddm.conf" {
    install_theme
    [ "$status" -eq 0 ]
    grep -q '^Current=dreamcoder$' "${SDDM_CONF}"
    ! grep -q '^Current=sddm-astronaut-theme$' "${SDDM_CONF}"
    grep -q '^CursorTheme=breeze$' "${SDDM_CONF}"
    grep -q '^\[Autologin\]$' "${SDDM_CONF}"
}

@test "install: adds a Theme section when sddm.conf has none" {
    printf '[General]\nNumlock=on\n' >"${SDDM_CONF}"
    install_theme
    [ "$status" -eq 0 ]
    grep -q '^Numlock=on$' "${SDDM_CONF}"
    [ "$(sed -n '/^\[Theme\]$/,$p' "${SDDM_CONF}" | grep -c '^Current=dreamcoder$')" -eq 1 ]
}

@test "install: backs up sddm.conf once and reinstalling keeps the original" {
    install_theme
    install_theme --mode light
    [ "$status" -eq 0 ]
    grep -q '^Current=sddm-astronaut-theme$' "${SDDM_CONF}.dreamcoder-backup"
}

@test "install: fails clearly without the upstream QML" {
    rm -rf "${BASE}"
    install_theme
    [ "$status" -eq 1 ]
    [[ "$output" == *"sddm-astronaut-theme"*"not found"* ]]
    grep -q '^Current=sddm-astronaut-theme$' "${SDDM_CONF}"
}

@test "install: refuses to replace a dreamcoder theme it did not create" {
    mkdir -p "${THEME}"
    printf 'foreign\n' >"${THEME}/Main.qml"
    install_theme
    [ "$status" -eq 1 ]
    [[ "$output" == *"not created by this script"* ]]
    [ "$(cat "${THEME}/Main.qml")" = "foreign" ]
}

@test "install: rejects an unknown mode" {
    install_theme --mode dusk
    [ "$status" -eq 2 ]
    [ ! -e "${THEME}" ]
}

@test "uninstall: restores sddm.conf and removes the theme" {
    install_theme
    install_theme --uninstall
    [ "$status" -eq 0 ]
    grep -q '^Current=sddm-astronaut-theme$' "${SDDM_CONF}"
    [ ! -e "${SDDM_CONF}.dreamcoder-backup" ]
    [ ! -e "${THEME}" ]
}

@test "install: copies without preserving the staging owner" {
    # cp -a kept the invoking user as owner of root-installed files.
    ! grep -q 'cp -a' "${REPO}/scripts/install-sddm-theme.sh"
    install_theme
    [ "$status" -eq 0 ]
    [ "$(stat -c %a "${THEME}")" = "755" ]
    [ "$(stat -c %a "${THEME}/theme.conf")" = "644" ]
}
