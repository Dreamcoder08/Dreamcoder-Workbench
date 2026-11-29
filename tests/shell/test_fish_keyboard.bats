#!/usr/bin/env bats
# ============================================================================
# 10-dreamcoder-keyboard.fish under fish 4 key notation: Delete deletes forward,
# alt-backspace kills a word, and ctrl-l keeps fish's scrollback-push default.
# ============================================================================

setup() {
    command -v fish >/dev/null || skip "fish not installed"
    CONF="${KEYBOARD_CONF:-${PWD}/DreamcoderShell/.config/fish/conf.d/10-dreamcoder-keyboard.fish}"
}

user_bind() {
    fish --no-config -i -c "source '${CONF}'; bind --user $1" 2>/dev/null
}

@test "fish keyboard: Delete deletes forward, Backspace deletes backward" {
    run user_bind delete
    [ "$output" = "bind delete delete-char" ]
    run user_bind backspace
    [ "$output" = "bind backspace backward-delete-char" ]
}

@test "fish keyboard: alt-backspace and ctrl-w kill the previous word" {
    run user_bind alt-backspace
    [ "$output" = "bind alt-backspace backward-kill-word" ]
    run user_bind ctrl-w
    [ "$output" = "bind ctrl-w backward-kill-word" ]
}

@test "fish keyboard: ctrl-arrows move by word" {
    run user_bind ctrl-left
    [ "$output" = "bind ctrl-left backward-word" ]
    run user_bind ctrl-right
    [ "$output" = "bind ctrl-right forward-word" ]
}

@test "fish keyboard: ctrl-l is left to fish's scrollback-push default" {
    run user_bind ctrl-l
    [ -z "$output" ]
}
