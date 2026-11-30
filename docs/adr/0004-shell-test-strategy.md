# ADR-004: Shell Test Strategy

## Status

Accepted, amended 2026-11-29 (see [Amendment](#amendment-2026-11-29)).

## Context

The repository contains shell scripts in `scripts/` that handle installation,
repair, status reporting, wallpaper management, and theme mode switching.
These scripts are critical to the user experience — a broken install script
can leave the system in an inconsistent state.

Previously, shell scripts had no automated testing. Changes were validated
manually, which was error-prone and discouraged refactoring.

## Decision

### Framework — bats (Bash Automated Testing System)

We use [bats](https://github.com/bats-core/bats-core) for testing shell scripts:

- **Test location**: `shell-tests/`
- **File convention**: `test_<unit>.bats` per script or functional area
- **Helper**: `test_helper.bash` for shared setup, assertions, and utilities

### Static analysis — shellcheck

All shell scripts are analyzed with shellcheck:

- **Shell target**: `--shell=bash`
- **Scope**: All `.sh` files in `scripts/`
- **Level**: `style` (most thorough)
- **Disabled warnings**: SC3043 (`local` — we target bash, not POSIX sh)
- **Enforcement**: `shellcheck --shell=bash scripts/*.sh` in CI

### Test structure

```
shell-tests/
├── test_helper.bash      # Shared utilities: mkTemp, assert_output, etc.
├── test_status.bats       # Tests for status.sh
├── test_doctor.bats       # Tests for doctor functionality
├── test_repair.bats       # Tests for repair mode
└── test_verify.bats       # Tests for verify / health check
```

### What to test

- **Exit codes**: Scripts should return 0 on success, non-zero on failure
- **Output correctness**: Expected stdout/stderr for given inputs
- **Edge cases**: Missing files, broken symlinks, environment variable overrides
- **Idempotency**: Running the same command twice should produce the same result

### What not to test

- System-level side effects (e.g., actual wallpaper changes) — tested in CI
  via dry-run flags where available
- Third-party tools (waypaper, ml4w-hooks) — assume they work correctly

## Consequences

Positive:
- Shell regressions caught in CI before reaching users
- bats tests are fast and run in CI alongside Python tests
- shellcheck enforces consistent, safe shell scripting practices

Negative:
- bats must be installed in CI (apt or brew)
- Not all scripts can be fully tested without a running desktop environment
- Test coverage for shell is voluntary (no fail-under threshold)

## Compliance

- `bats shell-tests/` must pass (or be explicitly skipped if dependencies missing)
- `shellcheck --shell=bash scripts/*.sh` must pass before merge
- All new scripts in `scripts/` must add corresponding `shell-tests/test_*.bats`

## Alternatives Considered

- **shunit2**: Rejected — less actively maintained, steeper assertion syntax
- **zunit**: Rejected — zsh-specific, we target bash
- **Manual testing only**: Rejected — too error-prone for critical scripts

## Amendment (2026-11-29)

The original layout drifted: new suites went to `tests/shell/` and
`tests/ml4w/`, while `shell-tests/` stayed in place but no workflow ran it. CI
ran only `tests/ml4w/` and one file of `tests/shell/`, so most shell tests never
executed, and `shell-tests/test_repair.bats` ran `repair.sh` against the real
`$HOME`.

The decision is now:

- **Test location**: `tests/shell/` for scripts and shell libraries, and
  `tests/ml4w/` for the ML4W overlay. CI runs both directories whole
  (`bats tests/shell/`, `bats tests/ml4w/`), never an enumerated file list.
- **Isolation**: a test that executes a script points `HOME`, `XDG_CONFIG_HOME`
  (the session may export it) and any path override at a `mktemp -d` sandbox.
  A test must never be able to reach the developer's real configuration.
- **Dependencies**: a case that needs an external tool calls
  `skip "<tool> not installed"` when it is missing, and CI installs the tool so
  the case really runs there.
- `shell-tests/` is removed. Its unique Herdr cases moved to `tests/shell/`.
  Its doctor and status cases were superseded by sandboxed suites. Its repair
  and verify cases only re-checked file existence (already asserted by
  `scripts/verify.sh`) or ran against the real `$HOME`, so they were dropped.

The Compliance section above reads with `tests/shell/` in place of
`shell-tests/`.
