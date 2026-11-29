#!/usr/bin/env bats
# scripts/status.sh classifies each app's background as dark or light. It used
# to match a hard-coded list of retired palette hexes, so the current Dreamcoder
# backgrounds (#000000 Dark, #f9f6f2 Light) always reported "unknown".

setup() {
    TEST_DIR="$(mktemp -d)"
    CONFIG="${TEST_DIR}/config"
    mkdir -p "${CONFIG}/opencode/themes" "${TEST_DIR}/dots/.opencode/themes"
    cat >"${TEST_DIR}/env.sh" <<SH
CONFIG_HOME="${CONFIG}"
DREAMCODER_DOTS_DIR="${TEST_DIR}/dots"
SH
}

teardown() { rm -rf "${TEST_DIR}"; }

with_background() {  # with_background <hex>
    for f in "${CONFIG}/opencode/themes/dreamcoder.json" "${TEST_DIR}/dots/.opencode/themes/dreamcoder.json"; do
        printf '{"defs": {"dreamBackground": "%s"}}\n' "$1" >"${f}"
    done
    printf 'bg = "%s"\n' "$1" >"${CONFIG}/starship.toml"
}

run_status() {  # run_status <light_start> <dark_start>
    run env DREAMCODER_DOTS_ENV="${TEST_DIR}/env.sh" DREAMCODER_LIGHT_START="$1" \
        DREAMCODER_DARK_START="$2" bash scripts/status.sh
}

@test "status: the current Dark background is detected as dark" {
    with_background "#000000"
    run_status 0 0
    [[ "$output" == *"✓ opencode=dark"* ]]
    [[ "$output" == *"✓ repo_opencode=dark"* ]]
    [[ "$output" == *"✓ starship=dark"* ]]
}

@test "status: the current Light background is detected as light" {
    with_background "#f9f6f2"
    run_status 0 24
    [[ "$output" == *"✓ opencode=light"* ]]
    [[ "$output" == *"✓ starship=light"* ]]
}

@test "status: a missing theme file stays unknown and fails the check" {
    run_status 0 0
    [ "$status" -eq 1 ]
    [[ "$output" == *"✗ opencode=unknown expected=dark"* ]]
}
