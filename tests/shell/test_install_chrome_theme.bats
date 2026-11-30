#!/usr/bin/env bats
# Tests for scripts/install-chrome-theme.sh (Chrome profile colour).

setup() {
    REPO="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    SANDBOX="$(mktemp -d)"
    export CHROME_HOME="${SANDBOX}/google-chrome"
    mkdir -p "${CHROME_HOME}/Default" "${SANDBOX}/bin"
    printf '{"profile": {"info_cache": {"Default": {}}}}\n' >"${CHROME_HOME}/Local State"
    printf '{"browser": {"theme": {"user_color2": 7}}}\n' >"${CHROME_HOME}/Default/Preferences"
    # No Chrome running unless a test says so.
    printf '#!/usr/bin/env bash\nexit 1\n' >"${SANDBOX}/bin/pgrep"
    chmod +x "${SANDBOX}/bin/pgrep"
    PREFS="${CHROME_HOME}/Default/Preferences"
}

teardown() {
    rm -rf "${SANDBOX}"
}

install_theme() {
    PATH="${SANDBOX}/bin:${PATH}" run bash "${REPO}/scripts/install-chrome-theme.sh" "$@"
}

@test "install: seeds every profile with the Dark accent" {
    install_theme
    [ "$status" -eq 0 ]
    grep -q '"user_color2":-5917444' "${PREFS}"
    [[ "$output" == *"1 Chrome profile(s)"* ]]
}

@test "install: --mode light seeds the Light accent" {
    install_theme --mode light
    [ "$status" -eq 0 ]
    grep -q "\"user_color2\":$((0xFF8B440C - (1 << 32)))" "${PREFS}"
}

@test "install: refuses while Chrome is running" {
    printf '#!/usr/bin/env bash\nexit 0\n' >"${SANDBOX}/bin/pgrep"
    install_theme
    [ "$status" -eq 1 ]
    [[ "$output" == *"close Chrome first"* ]]
    grep -q '"user_color2": 7' "${PREFS}"
}

@test "install: rejects an unknown mode" {
    install_theme --mode dusk
    [ "$status" -eq 2 ]
    grep -q '"user_color2": 7' "${PREFS}"
}

@test "uninstall: restores each profile from its backup" {
    install_theme
    install_theme --uninstall
    [ "$status" -eq 0 ]
    grep -q '"user_color2": 7' "${PREFS}"
    [ ! -e "${PREFS}.dreamcoder-backup" ]
}
