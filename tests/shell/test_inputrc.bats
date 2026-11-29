#!/usr/bin/env bats
# DreamcoderShell/.inputrc must only use names readline knows: an unknown one
# prints an error in every bash, python and other readline program at start-up.

@test "inputrc: readline accepts every directive" {
    run bash -c 'HOME="$(mktemp -d)"; bind -f "$1" 2>&1 | grep -v "line editing not enabled"; true' \
        _ "${BATS_TEST_DIRNAME}/../../DreamcoderShell/.inputrc"
    [ "$status" -eq 0 ]
    [ -z "$output" ]
}
