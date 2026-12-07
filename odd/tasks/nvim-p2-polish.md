# Neovim P2 Polish (Standalone Fallback, Idempotent Lualine, Live Reload)

Objective: harden `DreamcoderNvim/.config/nvim/init.lua` for Neovim 0.12+ with sane standalone defaults when `Gentleman.Dots` is absent, idempotent `ColorScheme`/`VeryLazy` lualine syncing, and `:DreamcoderReload` for live dark/light theme flips.
Branch: `feat/nvim-p2-polish` (branched from `main` at `c58b0bf`). Delivery: single reviewable work-unit commit; PR + merge after 10/10 CI checks. Test runner: `nvim --headless` (with and without `Gentleman.Dots`), `pytest tests/test_nvim_readability.py -v`.

## Specs

- **S1 — Standalone Neovim 0.12 fallback.** Keep `GENTLEMAN_DOTS_DIR` / `~/Gentleman.Dots` loading intact when present; when absent, apply sane Neovim 0.12 editor defaults (`number`, `relativenumber`, `termguicolors`, `clipboard = "unnamedplus"`, `undofile`, `signcolumn = "yes"`, `ignorecase`, `smartcase`, `updatetime = 250`, `ttimeoutlen = 0`, `mapleader = " "`, `vim.diagnostic.config({ virtual_text = true, severity_sort = true })`).
- **S2 — Idempotent lualine sync & `:DreamcoderReload`.** Sync `lualine` only when its theme differs from `vim.g.dreamcoder_lualine_theme`, re-sync on `ColorScheme` events, and expose `:DreamcoderReload` to reload the active `dreamcoder` mode live.

## Tasks

| ID | Specs | Route | Status | Evidence |
|----|-------|-------|--------|----------|
| T1 | S1-S2 | inline | done | `nvim --headless '+DreamcoderReload'` clean (`cs=dreamcoder-dark`, `cmd=2`, 0 warnings); 13/13 `tests/test_nvim_readability.py` passed |

Route declaration: inline (single file + test, <60 changed lines).

## Log

- **L1 (2026-12-07, user):** "yes autorizo todo and continue"
- **L2 (2026-12-07, live inspection):** `~/.config/nvim/lua` symlinks directly to `~/Gentleman.Dots/GentlemanNvim/nvim/lua` (full LazyVim + `blink.cmp` + `opencode.nvim` + `claude-code.lua` + `oil.lua`); `nvim --headless` boots cleanly on NVIM v0.12.7 with `cs=dreamcoder-dark`, `lualine_theme=true`, and 0 warnings.
