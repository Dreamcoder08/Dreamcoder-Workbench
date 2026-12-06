#!/usr/bin/env bats
# Tests for awww/swww backend resolution in set-wallpaper.sh and auto-colors.sh.

setup() {
    REPO="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    SANDBOX="$(mktemp -d)"
    export HOME="${SANDBOX}/home"
    mkdir -p "${HOME}" "${SANDBOX}/bin" "${SANDBOX}/dots/scripts"

    # Hermetic PATH with only standard utilities needed by the scripts.
    ln -s "$(command -v bash)" "${SANDBOX}/bin/bash"
    ln -s "$(command -v cat)" "${SANDBOX}/bin/cat"
    ln -s "$(command -v sed)" "${SANDBOX}/bin/sed"

    # Stub env and downstream hooks so tests verify backend selection cleanly.
    cat >"${SANDBOX}/env.sh" <<EOF
export DREAMCODER_DOTS_DIR="${SANDBOX}/dots"
EOF
    cat >"${SANDBOX}/dots/scripts/normalize-wallpaper-path.sh" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "${1:-}"
EOF
    cat >"${SANDBOX}/dots/scripts/wallpaper-hook.sh" <<EOF
#!/usr/bin/env bash
printf 'hook:%s\n' "\$1" >>"${SANDBOX}/calls.log"
EOF
    cat >"${SANDBOX}/dots/scripts/theme-auto.sh" <<EOF
#!/usr/bin/env bash
printf 'theme-auto:%s\n' "\$1" >>"${SANDBOX}/calls.log"
EOF
    chmod +x \
        "${SANDBOX}/dots/scripts/normalize-wallpaper-path.sh" \
        "${SANDBOX}/dots/scripts/wallpaper-hook.sh" \
        "${SANDBOX}/dots/scripts/theme-auto.sh"

    WALLPAPER="${SANDBOX}/dreamcoder-dark-orbital-dreadnought.jpg"
    printf 'fake-jpg\n' >"${WALLPAPER}"
}

teardown() {
    rm -rf "${SANDBOX}"
}

@test "set-wallpaper.sh prefers awww over swww when both exist" {
    cat >"${SANDBOX}/bin/awww" <<EOF
#!/usr/bin/env bash
printf 'awww:%s\n' "\$*" >>"${SANDBOX}/calls.log"
EOF
    cat >"${SANDBOX}/bin/swww" <<EOF
#!/usr/bin/env bash
printf 'swww:%s\n' "\$*" >>"${SANDBOX}/calls.log"
EOF
    chmod +x "${SANDBOX}/bin/awww" "${SANDBOX}/bin/swww"

    PATH="${SANDBOX}/bin" DREAMCODER_DOTS_ENV="${SANDBOX}/env.sh" \
        run bash "${REPO}/scripts/set-wallpaper.sh" "${WALLPAPER}"

    [ "$status" -eq 0 ]
    grep -q "^awww:img ${WALLPAPER} --transition-type wipe --transition-duration 2$" "${SANDBOX}/calls.log"
    ! grep -q "^swww:" "${SANDBOX}/calls.log"
    grep -q "^hook:${WALLPAPER}$" "${SANDBOX}/calls.log"
}

@test "set-wallpaper.sh falls back to swww when awww is absent" {
    cat >"${SANDBOX}/bin/swww" <<EOF
#!/usr/bin/env bash
printf 'swww:%s\n' "\$*" >>"${SANDBOX}/calls.log"
EOF
    chmod +x "${SANDBOX}/bin/swww"

    PATH="${SANDBOX}/bin" DREAMCODER_DOTS_ENV="${SANDBOX}/env.sh" \
        run bash "${REPO}/scripts/set-wallpaper.sh" "${WALLPAPER}"

    [ "$status" -eq 0 ]
    grep -q "^swww:img ${WALLPAPER} --transition-type wipe --transition-duration 2$" "${SANDBOX}/calls.log"
    grep -q "^hook:${WALLPAPER}$" "${SANDBOX}/calls.log"
}

@test "set-wallpaper.sh reports awww, swww, or hyprctl when no backend exists" {
    PATH="${SANDBOX}/bin" DREAMCODER_DOTS_ENV="${SANDBOX}/env.sh" \
        run bash "${REPO}/scripts/set-wallpaper.sh" "${WALLPAPER}"

    [ "$status" -eq 1 ]
    [[ "$output" == *"awww, swww, or hyprctl"* ]]
}

@test "auto-colors.sh queries awww when no arg or ML4W cache is present" {
    cat >"${SANDBOX}/bin/awww" <<EOF
#!/usr/bin/env bash
printf 'DP-1: 3840x2160, currently displaying: image: %s\n' "${WALLPAPER}"
EOF
    chmod +x "${SANDBOX}/bin/awww"

    PATH="${SANDBOX}/bin" DREAMCODER_DOTS_ENV="${SANDBOX}/env.sh" \
        run bash "${REPO}/scripts/auto-colors.sh"

    [ "$status" -eq 0 ]
    grep -q "^theme-auto:${WALLPAPER}$" "${SANDBOX}/calls.log"
}

@test "auto-colors.sh falls back to swww query when awww is absent" {
    cat >"${SANDBOX}/bin/swww" <<EOF
#!/usr/bin/env bash
printf 'DP-1: 3840x2160, currently displaying: image: %s\n' "${WALLPAPER}"
EOF
    chmod +x "${SANDBOX}/bin/swww"

    PATH="${SANDBOX}/bin" DREAMCODER_DOTS_ENV="${SANDBOX}/env.sh" \
        run bash "${REPO}/scripts/auto-colors.sh"

    [ "$status" -eq 0 ]
    grep -q "^theme-auto:${WALLPAPER}$" "${SANDBOX}/calls.log"
}
