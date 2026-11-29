#!/usr/bin/env bats
# ============================================================================
# Tests for scripts/doctor.sh
# ============================================================================

setup() {
    TEST_DIR="$(mktemp -d)"
    export DREAMCODER_DOTS_DIR="${TEST_DIR}"
    export HOME="${TEST_DIR}"
    mkdir -p "${TEST_DIR}/lib" "${TEST_DIR}/scripts" "${TEST_DIR}/.config"
    cp lib/*.sh "${TEST_DIR}/lib/"
    cp scripts/doctor.sh "${TEST_DIR}/scripts/"
}

teardown() {
    rm -rf "${TEST_DIR}"
}

@test "doctor.sh has valid syntax" {
    run bash -n scripts/doctor.sh
    [ "$status" -eq 0 ]
}

# ── theme health interpreter ────────────────────────────────────────────────
# verify-theme-health.py needs jsonschema (a dev extra). A repo .venv without
# it used to crash the doctor with a ModuleNotFoundError traceback.

fake_python() {  # fake_python <path> <has_jsonschema: 0|1>
    mkdir -p "$(dirname "$1")"
    cat >"$1" <<SH
#!/usr/bin/env bash
if [[ "\$1" == "-c" ]]; then [[ "\$2" == *jsonschema* ]] && exit $(( 1 - $2 )); exit 0; fi
if [[ "\$1" == *verify-theme-health.py ]]; then echo "health ran via $1"; exit 0; fi
exit 0
SH
    chmod +x "$1"
}

run_doctor() {
    printf '#!/usr/bin/env bash\nexit 0\n' >"${TEST_DIR}/scripts/verify-theme-health.py"
    PATH="${TEST_DIR}/bin:${PATH}" run timeout 60 bash "${TEST_DIR}/scripts/doctor.sh"
}

@test "doctor: theme health uses the repo venv when it has jsonschema" {
    fake_python "${TEST_DIR}/.venv/bin/python3" 1
    fake_python "${TEST_DIR}/bin/python3" 1
    run_doctor
    [[ "$output" == *"health ran via ${TEST_DIR}/.venv/bin/python3"* ]]
}

@test "doctor: theme health falls back to python3 when the venv lacks jsonschema" {
    fake_python "${TEST_DIR}/.venv/bin/python3" 0
    fake_python "${TEST_DIR}/bin/python3" 1
    run_doctor
    [[ "$output" == *"health ran via ${TEST_DIR}/bin/python3"* ]]
    [[ "$output" != *"Traceback"* ]]
}

@test "doctor: without any python that has jsonschema it warns with the fix" {
    fake_python "${TEST_DIR}/.venv/bin/python3" 0
    fake_python "${TEST_DIR}/bin/python3" 0
    run_doctor
    [[ "$output" != *"health ran via"* ]]
    [[ "$output" == *"theme health skipped"*"uv sync --extra dev"* ]]
}

@test "doctor: structured health imports the package from src" {
    # The package lives in src/; a PYTHONPATH of scripts/ made every run print
    # "No module named 'dreamcoder_theme'" instead of the structured report.
    mkdir -p "${TEST_DIR}/src/dreamcoder_theme"
    : >"${TEST_DIR}/src/dreamcoder_theme/__init__.py"
    printf 'print("structured health ran")\n' >"${TEST_DIR}/src/dreamcoder_theme/control.py"
    printf '#!/usr/bin/env bash\nexit 0\n' >"${TEST_DIR}/scripts/verify-theme-health.py"
    run timeout 60 env -u PYTHONPATH bash "${TEST_DIR}/scripts/doctor.sh"
    [[ "$output" == *"structured health ran"* ]]
    [[ "$output" != *"No module named 'dreamcoder_theme'"* ]]
}
