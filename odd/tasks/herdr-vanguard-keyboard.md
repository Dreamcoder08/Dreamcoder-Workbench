# Herdr Vanguard Keyboard-First Upgrade (`dc-links`, `dc-copy`, `agent.select`)

Objective: bring Dreamcoder's `herdr-app` (v0.1.20) setup to keyboard-first vanguard parity with Gentleman Programming / Neovim / tmux workflows: `Ctrl+click` file:line opening in Neovim (`dc-links`), native Vim copy mode (`dc-copy`), and direct `agent.select:1..9` jumps.
Branch: `feat/herdr-vanguard-keyboard` (branched from `main` at `396b4fe`). Delivery: reviewable work-unit commits per task; push/PR at close. Test runner: `herdr-app check` (10/10 custom mods, 0 warnings), `node --test tests/herdr_mods/*.test.mjs`, `pytest tests/ -q`, `PYTHONPATH=src python3 scripts/verify-repo-sync.py`, `python3 scripts/validate-markdown-links.py`.

## Specs

- **S1 — `dc-links` Neovim terminal link handler (`link_handlers`, v0.1.17+).** "en la vanguardi en mis custom contrastalas con la informacion de la web y mas" / "has lo que haria gentleman programing y avanza". Clicking a local code/text file path (with optional `:line` / `:line:col` / `#L5`) in a terminal opens it directly in Neovim (`pane.split` right beside the terminal) at the exact line/column; remote paths and binary/media files (`.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`, `.pdf`, `.svg`) return `"pass"` for Herdr's native opener. Wired via `"link_handlers": ["dc-links"]` in `layouts/gentle-shell.json`.
- **S2 — `dc-copy` Vim copy mode (`terminal.select` / `terminal.adjust_selection` / `terminal.copy`, v0.1.16+).** Keyboard-only copy mode popup (`ctrl-shift-space` in `terminal` + `"Dreamcoder"` command palette entry) supporting `h/j/k/l`, arrows, `0/$`, `ctrl-u`/`ctrl-d`, `g/G`, `v` (visual), `V` (line), `w` (word), `y`/`Enter` (yank + clear + dismiss), and `Esc`/`q` (cancel + clear + dismiss). Passes `herdr-app check` with 0 warnings and avoids `View.close()` collision.
- **S3 — Direct `agent.select:1..9`, repo sync coverage, and docs.** Add `alt-shift-1`..`alt-shift-9` → `agent.select:1`..`9` in `keys.json`; whitelist `dc-links` and `dc-copy` in `.gitignore`; add both to `scripts/verify-repo-sync.py` (`HERDR_APP_CUSTOM_MODS`), `tests/test_gentle_shell_theme.py`, `DreamcoderHerdr/.config/herdr-app/AGENTS.local.md`, and `docs/herdr.md`.

## Tasks

| ID | Specs | Route | Status | Evidence |
|----|-------|-------|--------|----------|
| T1 | S1 | inline | done | `dc-links` (`mod.json`, `open.js`, `link.js`) + `gentle-shell.json` `link_handlers`; `herdr-app check` 0 warnings; 5/5 node tests (`dc-links.test.mjs`) |
| T2 | S2 | inline | done | `dc-copy` (`mod.json`, `keys.js`, `main.js`) Vim copy mode; `herdr-app check` 0 warnings; 4/4 node tests (`dc-copy.test.mjs`) |
| T3 | S3 | inline | done | `keys.json` (`ctrl-shift-space`, `alt-shift-1..9`), `.gitignore`, `verify-repo-sync.py` (10/10 mods `OK`), `docs/herdr.md`, `AGENTS.local.md`, 35/35 pytest + markdown links green |

Route declaration: all tasks run inline. Each unit is under 100 changed lines and must be verified sequentially with live `herdr-app check` and `herdr-app status` against `~/.config/herdr-app`.

## Log

- **L1 (2026-12-07, user):** "en la vanguardi en mis custom contrastalas con la informacion de la web y mas"
- **L2 (2026-12-07, user):** "has lo que haria gentleman programing y avanza"
- **L3 (2026-12-07, API verification):** Confirmed v0.1.20 `AGENTS.md:1173-1220` (`link_handlers` in `mod.json`, exported `handleLink(click)` in `link.js`, root `"link_handlers": [...]` in layout) and `AGENTS.md:852-871` (`terminal.select`, `terminal.adjust_selection`, `terminal.copy`, `terminal.clear_selection`, `focused().selection`).
