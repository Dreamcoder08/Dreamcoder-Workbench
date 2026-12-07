# Dreamcoder Workbench Vanguard P0 + P1

Objective: eliminate concrete P0 bugs and P1 Vim/shell keybind collisions across OpenCode, Tmux, Zellij, Ghostty, Kitty, Starship, Shell, Git, Lazygit, and Waybar so the entire workbench matches 2026 keyboard-first engineering standards.
Branch: `feat/workbench-vanguard-p0-p1` (branched from `main` at `4ea9fde`). Delivery: reviewable work-unit commits per task (lower-case Conventional Commit subjects); push/PR at close. Test runner: `pytest tests/ -q`, `bats tests/`, `ruff`, `mypy`, `python3 scripts/validate-markdown-links.py`, `PYTHONPATH=src python3 scripts/verify-repo-sync.py`.

## Specs

- **S1 — OpenCode LSP correctness & cleanliness.** Fix `oxlint` (`--dsp` → `--lsp`), fix `eslint` (`vscode-eslint-language-server --stdio`), disable duplicate `pyright` alongside `basedpyright`, remove hardcoded `/home/dreamcoder08/go/bin` in `gopls` env, and remove tracked `instructions/oauth-preflight.md.correction-bak`.
- **S2 — Tmux & Zellij reliability and Vim hygiene.** Fix `tmux-continuum` TPM ordering, switch `bind f` session picker to `display-popup -E`, add `-d "#{pane_current_path}"` to `lazygit`/`yazi` popups, add `allow-passthrough on` and `xterm-ghostty:RGB` in `DreamcoderTmux/.tmux.conf`. Enable `default_mode "locked"` in `DreamcoderZellij/.config/zellij/config.kdl` and remove 4 tracked `*.bak.*` files.
- **S3 — Ghostty 1.4 & Kitty 0.51 keybind/perf hygiene.** Fix inverted `resize_split` (`j=down, k=up`) in Ghostty, move `ctrl+t`/`ctrl+w` to `ctrl+shift+t`/`ctrl+shift+w` in Ghostty & Kitty so Vim `<C-w>` and Fish/fzf `<C-w>`/`<C-t>` work cleanly, tighten Kitty `allow_remote_control socket-only`, set Wayland-friendly `repaint_delay 8` + `sync_to_monitor yes`, remove stale `$HOME/.dotfiles/scripts/auto-colors.sh` and tracked Ghostty backup files.
- **S4 — Starship, Shell, Git, Lazygit, and Waybar fixes.** Fix Starship `fg:diag` → `fg:diagnostic` (in renderer + generated file), add Yazi `--cwd-file` wrapper `y()` in Fish, fix `AGENTS.md` compliance (`[[ ]]`, remove POSIX-breaking `find`/`grep`/`sed` aliases) in `dreamcoder-modern.sh`, modernize `DreamcoderGit/.config/git/config` (`delta` pager, `rerere`, `fetch.prune`, `branch.sort`, `rebase.autoStash`), remove hardcoded `"Catppuccin Latte"` in `DreamcoderLazygit/.config/lazygit/config.yml`, and fix Waybar `window-rewrite` + `class<com.mitchellh.ghostty>`.

## Tasks

| ID | Specs | Route | Status | Evidence |
|----|-------|-------|--------|----------|
| T1 | S1 | inline | done | `opencode.json` (`oxlint --lsp`, `vscode-eslint-language-server --stdio`, removed duplicate `pyright` and hardcoded `gopls` PATH) + removed `.correction-bak`; JSON valid |
| T2 | S2 | inline | done | `.tmux.conf` (TPM at EOF for `tmux-continuum`, `display-popup -E` fzf picker, `-d "#{pane_current_path}"` popups, `allow-passthrough on`, `xterm-ghostty:RGB`); `zellij/config.kdl` (`default_mode "locked"`, `session_serialization`, `scrollback_editor "nvim"`) + removed 4 `*.bak.*` |
| T3 | S3 | inline | done | Ghostty (`ctrl+shift+t/w`, fixed inverted `resize_split:down/up`, removed 2 backup files); Kitty (`ctrl+shift+t/w`, `allow_remote_control socket-only`, `repaint_delay 8`, `sync_to_monitor yes`, removed legacy `$HOME/.dotfiles` bind) |
| T4 | S4 | inline | done | Starship (`fg:diagnostic bold` in `renderers_starship.py` + `starship.toml` + `test_dark_cross_app_states.py`), Fish `y.fish` `--cwd-file` wrapper, `dreamcoder-modern.sh` (`[[ ]]`, POSIX-safe), `git/config` (`delta`, `rerere`, `fetch.prune`, `branch.sort`, `rebase.autoStash`), Waybar (`{icon} {windows}`, `com.mitchellh.ghostty`); 255/255 targeted pytest green |

Route declaration: all tasks run inline. Each unit is small (<100 changed lines) and touches config/renderer files verified sequentially by the shared test suite.

## Log

- **L1 (2026-12-07, user):** "pero no solo en herdr en todo mis custom que tengo en dreamcoder workbench"
- **L2 (2026-12-07, audit):** Full workbench audit across Neovim 0.12.7, Ghostty 1.4.0, Kitty 0.51.1, Tmux, Zellij 0.46.1, Fish 4.9.3, Starship 1.28.0, Git, Lazygit, Waybar, and OpenCode surfaced P0 bugs and P1 keybind/hygiene gaps.
- **L3 (2026-12-07, user):** "yes" (authorized P0 + P1 ODD execution).
