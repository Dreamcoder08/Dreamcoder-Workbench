# Herdr App v0.1.20 Full Customization Upgrade

Objective: bring the entire `herdr-app` (v0.1.20) customization—custom mods, themes, keybindings, `gentle-shell` layout, `programs.json`, repo verification, and docs—to 10/10 parity with the official v0.1.20 contracts (`AGENTS.md`, `herdr.d.ts`, `layouts/main.json`).
Branch: `feat/herdr-app-v0-1-20` (branched from `main` at `ca1f3de`). Delivery: one reviewable work-unit commit per task; push/PR decided by user at close. Test runner: `herdr-app check` on all 8 custom mods, live `herdr-app status`, `pytest tests/ -q`, `node --test tests/herdr_mods/*.test.mjs`, `python3 scripts/validate-markdown-links.py`.

## Specs

- **S1 — Zero-warning mods & keyboard-focusable panels.** "ten en cuenta que herdr-app se ha actualizado asi que debes actualziar mi customatizacion y mas consultando la documentacion ofical actualziada y mas" / "continua con todo de forma autonoma todo debe estar actualizado y 10/10 las task deben estar bien detalladas para el flujo ODD". Every custom mod (`needs-you`, `dc-panels`, `prs`, `verify`, `dispatch`, `flow`, `dc-status`, `dc-engram`) passes `herdr-app check` with zero warnings (all `checking()` guards in place, no `View.close()` collisions, hidden-window polling paused, `hc([...])` used). Right-column panels (`prs`, `flow`) opt into `"focusable": true` so `pane.go` (`alt-h/j/k/l`) can focus them and `r` refreshes them.
- **S2 — `gentle-shell` v0.1.20 Settings > Look options.** `DreamcoderHerdr/.config/herdr-app/layouts/gentle-shell.json` declares `options` in Settings > Look (`pane_gaps` and unfocused `veil`) following `layouts/main.json` and `AGENTS.md`, while preserving all existing Gentle Shell + Dreamcoder cockpit invariants and zero `.error` files live.
- **S3 — `programs.json` token parity & `verify-repo-sync.py` `herdr-app` validation.** Verify `DreamcoderHerdr/.config/herdr-app/programs.json` tile/color values against canonical `tokens.json` with automated tests, and ensure `herdr-app` themes, layout, and keys stay validated in `tests/` and `scripts/verify-repo-sync.py`.
- **S4 — Complete documentation & end-to-end live verification.** Update `docs/herdr.md` and `DreamcoderHerdr/.config/herdr-app/AGENTS.local.md` to reflect every v0.1.20 capability, verify live `herdr-app status` (`errors: []`), `herdr-app check` (8/8 clean, 0 warnings), markdown links, and full `pytest` suite.

## Tasks

| ID | Specs | Route | Status | Evidence |
|----|-------|-------|--------|----------|
| T0 | S1-S4 (baseline) | inline | done | `ca1f3de` (on `main`: `View.close` fix, 5 `checking()` guards, palette entries, v0.1.20 keys, `veil`/`focus_lone`/`program_background`/`bare`, 23-key themes, `AGENTS.local.md`) |
| T1 | S1 | inline | done | `cdc2790`; 8/8 `herdr-app check` passed with 0 warnings; `prs` and `flow` `focusable: true` |
| T2 | S2 | inline | done | live `herdr-app do layout.switch '{"name":"gentle-shell"}'` + `herdr-app status` (`errors: []`); `test_gentle_shell_layout_declares_v0_1_20_look_options` |
| T3 | S3 | inline | done | `test_programs_json_tiles_align_with_dark_palette_tokens`; live `PYTHONPATH=src python3 scripts/verify-repo-sync.py` → `dreamcoder sync: OK` (with real `herdr` + `herdr-app check`); 35/35 tests green |
| T4 | S4 | inline | done | `docs/herdr.md` & `AGENTS.local.md` updated; `scripts/validate-markdown-links.py` clean; full pre-commit suite green |

Route declaration: all tasks run inline. Each unit is well under 100 changed lines, shares `tests/test_gentle_shell_theme.py` / `tests/test_herdr_app_theme.py`, and must be validated sequentially against the single live `~/.config/herdr-app` symlinked checkout.

## Log

- **L1 (2026-12-07, user):** "ten en cuenta que herdr-app se ha actualizado asi que debes actualziar mi customatizacion y mas consultando la documentacion ofical actualziada y mas"
- **L2 (2026-12-07, user):** "continua con todo de forma autonoma todo debe estar actualizado y 10/10 las task deben estar bien detalladas para el flujo ODD"
- **L3 (2026-12-07, baseline):** Commit `ca1f3de` landed on `main` with initial v0.1.20 upgrade (26 files, 17/17 herdr tests passing, 49/49 JSON valid). Live `herdr-app --version` confirmed `herdr-app 0.1.20`; `herdr-app status` returned `"errors": []`.
- **L4 (2026-12-07, live `herdr-app check` audit):** 5/8 custom mods (`prs`, `verify`, `flow`, `dc-status`, `dc-engram`) passed with 0 warnings; 3/8 (`needs-you`, `dc-panels`, `dispatch`) passed with 1 stranded-task warning each because `cx.spawn`/`cx.timer.after` in `init()` lacked `if (checking()) return;`.
