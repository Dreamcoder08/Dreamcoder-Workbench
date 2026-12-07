# Dreamcoder Workbench — Local Herdr App Notes

This `~/.config/herdr-app` directory is stowed from `DreamcoderHerdr/.config/herdr-app` in `dreamcoder-workbench`. Shipped files (`AGENTS.md`, `herdr.d.ts`, `gpui-kit.d.ts`, `layouts/main.json`, etc.) are ignored by `.gitignore` and rewritten by Herdr on startup.

## Themes (Generated — Do Not Hand-Edit)

Run `./scripts/dreamcoder sync` (or `./scripts/dreamcoder light|dark`) from `dreamcoder-workbench` to regenerate:

- `themes/dreamcoder-dark.json` and `themes/dreamcoder-light.json` (`src/dreamcoder_theme/renderers_herdr.py`)
- `themes/dreamcoder-shell-dark.json` and `themes/dreamcoder-shell-light.json` (`src/dreamcoder_theme/renderers_gentle_shell.py`)
- `mods/gentle-*/tokens.js` (`gentle_tokens_js_content`)

## Layouts

- `layouts/gentle-shell.json` (`alt-c`): primary Dreamcoder cockpit (Gentle Shell Desktop + Dreamcoder right-column panels `files`, `prs`, `flow`, status bar `dc-panels`, `dc-status`, `verify`, `needs-you` floating rail, plus Settings › Look options `pane_gaps` and `unfocused_veil`).
- `layouts/main.json` (`alt-m`): shipped Herdr default layout, themed via `settings.json` (`dreamcoder-light` / `dreamcoder-dark`).

## Custom Cockpit Mods

- `dispatch` (`alt-s`): launch agent in a fresh worktree (`hwt`) or current folder.
- `dc-engram` (`alt-e`): search project memories from Engram.
- `verify` (`alt-t` / `alt-shift-t`): background lint/test runner via `hc`.
- `prs` (`alt-p`), `flow` (`alt-o`): focusable (`"focusable": true`) right-column panels (`r` refreshes, `h`/`left`/`Esc` returns to terminal).
- `dc-panels` (`alt-b`), `dc-status`: right-column switcher and 400-line work-unit budget bar.
- `needs-you` (`alt-n` / `alt-a`): blocked-agent jump and squad overview.
- `dc-links` (`link_handlers` in `gentle-shell.json`): opens local `file:line(:col)` Ctrl+clicks directly in Neovim (`pane.split`), passing media/remote paths through.
- `dc-copy` (`ctrl-shift-space` in terminal): keyboard-only Vim copy mode (`h/j/k/l`, `ctrl-u/d`, `g/G`, `0/$`, `v/V/w`, `y` yank, `Esc`/`q` cancel).
- Direct agent jumps: `alt-shift-1`..`alt-shift-9` (`agent.select:1..9`).

All cockpit actions are registered under the `"Dreamcoder"` group in `ctrl-shift-p` (Command Palette).

## Mod Rules (Herdr v0.1.20+)

- Keep `"place": "none"` in `mod.json` so layouts control placement.
- Guard `exec`, `hc`, `readTextFile`, and timers with `if (checking()) return;` for `herdr-app check`.
- Pause background polling timers when `window()?.visible === false`.
- Never name a dismiss helper `close()` on a `View` subclass (`View.close(cx)` is Herdr's teardown hook); use `dismiss()`.
- Prefer `hc([...])` from `"herdr"` over `exec("hc", ...)`.
- Run `node --test tests/herdr_mods/*.test.mjs` and `pytest tests/test_herdr_app_theme.py tests/test_gentle_shell_theme.py` after edits.
