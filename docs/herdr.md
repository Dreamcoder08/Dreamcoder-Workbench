# Herdr Integration

← Back to [docs/README.md](README.md)

> Version-bound Herdr compatibility contracts, repository-owned generated
> variants, and deployment profile settings. Live configuration is never part of
> this repository.

## Onboarding a new Herdr version

- [ ] Detect the installed binary version (`herdr --version`) and its exact config path
- [ ] Capture evidence: binary identity, `herdr config check`, reload command, config path (see the contract table)
- [ ] Generate the versioned variant(s) under `DreamcoderHerdr/.config/herdr/dreamcoder/` from the canonical `tokens.json`
- [ ] Verify repo sync: `python3 scripts/verify-repo-sync.py`

## Supported runtime contracts

Herdr integration is gated by complete, version-bound evidence. A profile is
usable only when every asserted behavior is present and unambiguous. Detection
matches the exact installed version; an absent, upgraded, downgraded, or
incompletely profiled binary fails closed without modifying any Herdr
configuration.

| Profile | Version | Validation | Reload | Config path | Notes |
| --- | --- | --- | --- | --- | --- |
| `herdr-0.7.3` | 0.7.3 | `herdr config check` | `herdr server reload-config` | `~/.config/herdr/config.toml` | Pre-existing supported profile |
| `herdr-0.8.0` | 0.8.0 | `herdr config check` | `herdr server reload-config` | `~/.config/herdr/config.toml` (overridable by `HERDR_CONFIG_PATH`) | Installed-binary evidence |
| `herdr-0.8.2` | 0.8.2 | Source-derived | `herdr server reload-config` | XDG config path (overridable by `HERDR_CONFIG_PATH`) | Public upstream source; no local runtime observation |
| `herdr-0.9.1` | 0.9.1 | `herdr config check` | `herdr server reload-config` | `~/.config/herdr/config.toml` (overridable by `HERDR_CONFIG_PATH`) | Installed-binary evidence |
| `herdr-0.9.3` | 0.9.3 | `herdr config check` | `herdr server reload-config` | `~/.config/herdr/config.toml` (overridable by `HERDR_CONFIG_PATH`) | Official release-asset evidence; not the installed binary |
| `herdr-0.9.4` | 0.9.4 | `herdr config check` | `herdr server reload-config` | `~/.config/herdr/config.toml` (overridable by `HERDR_CONFIG_PATH`) | Official release-asset evidence; not the installed binary |
| `herdr-0.9.5` | 0.9.5 | `herdr config check` | `herdr server reload-config` | `~/.config/herdr/config.toml` (overridable by `HERDR_CONFIG_PATH`) | Official release-asset evidence; not the installed binary |

### Herdr 0.8.0 installed-binary evidence

Observed exactly from the installed executable, with nothing beyond it asserted:

- Executable: `herdr`, version `0.8.0`
- Binary SHA-256:
  `b872ea7e40fa2cb17e857ac9b62b1bf26db7b403c622f5d2f3f5b35f6e9acd28`
- Default config confirms `[ui] pane_scrollbars = false`
- Config validation: `herdr config check`
- Reload command: `herdr server reload-config`
- Config path: `~/.config/herdr/config.toml`, overridable via `HERDR_CONFIG_PATH`

The 0.8.0 variant reuses the previously evidenced theme and keys structure and
adds only the observed 0.8.0 deltas: `[ui] pane_scrollbars = false` and the
binary identity above.

### Herdr 0.8.2 source-derived evidence

The `herdr-0.8.2` profile is grounded in the official `v0.8.2` source at commit
`9eb521456ac0d19d3ab3d9d7cea3cca10baa8a4c`; it is not a claim about an
observed local runtime. The source establishes `catppuccin-latte` as the light
base and the custom `sidebar_bg`, `active_row_bg`, and `selection_bg` tokens.
See the complete hashes and procedural boundaries in
[`herdr-contract-evidence.md`](../src/dreamcoder_theme/herdr-contract-evidence.md).

### Herdr 0.9.1 installed-binary evidence

Observed from the executable installed by `herdr update` (0.9.0 → 0.9.1):

- Executable: `~/.cargo/bin/herdr`, version `0.9.1`
- Binary SHA-256:
  `2a02fed16beb651ef006e1d43f048f652ca4dc58ad053cd2d44450563d5c54b7`
- Config validation: `herdr config check`. In 0.9.1 it is strict: unknown keys
  (`theme.custom.*`, `ui.*`) and unknown theme names are reported as issues and
  exit non-zero, so a passing check proves every emitted field is recognized.
- Reload command: `herdr server reload-config`
- Config path: `~/.config/herdr/config.toml`, overridable via `HERDR_CONFIG_PATH`
- Default-config deltas relevant to the Dreamcoder variant (`herdr --default-config`):
  `[ui] pane_scrollbars` now defaults to `true` (the variant keeps `false`);
  `[ui] accent` defaults to the named color `"cyan"` (the variant pins a hex);
  `[keys] prefix` defaults to `"ctrl+b"` and `previous_agent` / `next_agent` /
  `focus_agent` are unset by default (the variant keeps `ctrl+a` and its agent
  bindings); `catppuccin-latte` is a valid built-in theme name.

The 0.9.1 variants carry the same field set as 0.8.2 (catppuccin base,
`catppuccin-latte` for Light, sidebar/active-row/selection tokens). Each
generated variant passed `HERDR_CONFIG_PATH=<variant> herdr config check`. A
live reload was not observed (the server was not running when captured).

### Herdr 0.9.3 release-asset evidence

Observed from the official `v0.9.3` release asset `herdr-linux-x86_64`
(`ogulcancelik/herdr`), executed from a scratch directory with a throwaway
`HOME`. This is **not** installed-binary evidence: the host still runs 0.9.1.

- Asset SHA-256:
  `18a8dc65f1c2fa485884344356dea1cfd911c6f06cf46fa78e193f4087f4dba7`,
  `--version` prints `herdr 0.9.3`
- Config validation: `herdr config check`, still strict on unknown keys and
  theme names (exit 1). Each generated variant passed
  `HERDR_CONFIG_PATH=<variant> herdr config check` with `config: ok`.
- Reload command: `herdr server reload-config` (not observed live)
- Config path: `~/.config/herdr/config.toml`, overridable via `HERDR_CONFIG_PATH`
- Default-config deltas against 0.9.1: an unbound `[keys] clear_pane` and a
  commented `startup_per_agent_delay_ms = 100`; neither touches the theme,
  custom, or ui fields the variant emits.

The 0.9.3 variants carry the 0.9.1 field set and are byte-identical to it.
Detection matches the exact installed version, so on a 0.9.1 host the 0.9.1
profile stays active; the 0.9.3 profile applies after `herdr update`. With both
profiles present, 0.9.2 sits between them and fails closed (as 0.9.0 does); no
0.9.2 evidence exists to profile it.

### Herdr 0.9.4 and 0.9.5 release-asset evidence

Observed from the official `v0.9.4` and `v0.9.5` release assets
`herdr-linux-x86_64` (`ogulcancelik/herdr`, published 2026-10-13 and
2026-10-14), each executed from a scratch directory. This is **not**
installed-binary evidence at capture time.

- Asset SHA-256, 0.9.4:
  `493304fbefb0ed0ea0455f373b47f48d24e8774bc7974f4c916ad2e937675b23`,
  `--version` prints `herdr 0.9.4`
- Asset SHA-256, 0.9.5:
  `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`,
  `--version` prints `herdr 0.9.5`
- Config validation: `herdr config check`, still strict on unknown keys (exit
  1). Each generated variant passed
  `HERDR_CONFIG_PATH=<variant> herdr config check` with `config: ok` on both
  versions.
- Reload command: `herdr server reload-config` (not observed live)
- Config path: `~/.config/herdr/config.toml`, overridable via `HERDR_CONFIG_PATH`
- Default-config deltas against 0.9.3: one Windows-only
  `[server] allow_unelevated_clients` key, which no variant emits. The 0.9.4
  and 0.9.5 default configs are byte-identical to each other, so no theme,
  custom, or ui field changed in either release.

The 0.9.4 and 0.9.5 variants carry the 0.9.1 field set and are byte-identical
to it. Detection matches the exact installed version, so a host keeps its own
profile until `herdr update` installs a profiled release.

## Generated repository variants

Versioned variants are generated from the Dreamcoder Workbench canonical tokens
(`DreamcoderThemes/dreamcoder/tokens.json`) by the theme sync and checked in so
drift is detectable:

```text
DreamcoderHerdr/.config/herdr/dreamcoder/
  0.7.3/config.dark.toml
  0.7.3/config.light.toml
  0.8.0/config.dark.toml
  0.8.0/config.light.toml
  0.8.2/config.dark.toml
  0.8.2/config.light.toml
  0.9.1/config.dark.toml
  0.9.1/config.light.toml
  0.9.3/config.dark.toml
  0.9.3/config.light.toml
  0.9.4/config.dark.toml
  0.9.4/config.light.toml
  0.9.5/config.dark.toml
  0.9.5/config.light.toml
```

- Each variant carries the header `# Managed by Dreamcoder; repository variant only.`
- Light renders Dreamcoder Light; dark renders Dreamcoder dark.
- The 0.8.0 variants include `pane_scrollbars = false`.
- The 0.8.2, 0.9.1, 0.9.3, 0.9.4, and 0.9.5 Light variants use
  `catppuccin-latte`; every 0.8.2 and later variant explicitly maps sidebar,
  active-row, and navigation-selection backgrounds.
- Active/live configuration (`~/.config/herdr/config.toml`, or whatever
  `HERDR_CONFIG_PATH` points to) stays out of git. The repository only ever
  ships static, versioned variants.

## Deployment profiles

`DreamcoderProfiles/deploy/` holds repository-safe deployment profiles:

- `desktop-arch.json` — desktop Arch Linux deployment; supports the full
  light/dark schedule via systemd timers. Herdr `[ui] pane_scrollbars` follows the
  Herdr default (`false`).
- `mobile-termux.json` — mobile Termux/Moshi deployment; selects Dreamcoder
  Light and disables Herdr pane scrollbars for narrow screens. It contains
  rendering settings only — never a device address, username, key, or host
  runtime state.

## Verification

```bash
python3 scripts/verify-repo-sync.py
```

This checks that every generated variant matches the renderer byte-for-byte,
that deployment profiles validate against their schema, that the mobile profile
selects Light with pane scrollbars disabled, that the source manifest is
present, and that no sensitive material exists in the synchronization surface.
When `herdr` is installed, the verifier additionally runs `herdr config check`
against a temporary copy of the light variant for the installed version (the
0.8.0 variant when that version has no profile) using `HERDR_CONFIG_PATH`
(never the live configuration). When `herdr` is absent, that step is skipped
safely.

## Live switching

`scripts/herdr-theme-switch.sh` detects the installed Herdr version, selects
the matching generated dark or light variant, and requests a live config
reload. It resolves the selector from `HERDR_CONFIG_PATH` first, then
`XDG_CONFIG_HOME`, then `~/.config/herdr/config.toml`.

The switcher deploys the selected variant as `config.<mode>.toml` next to the
selector and points `config.toml` at it, so Herdr's own writes never touch the
checked-in repository variants. Top-level scalar keys already present in the
deployed copy (for example `onboarding`) are preserved across switches.

When the installed version is newer than every complete checked-in profile, the
switcher uses the newest generated variant as a compatibility fallback, but only
after `herdr config check` (with `HERDR_CONFIG_PATH` pointed at that variant)
accepts it. An older or unrecognised version leaves the selector unchanged.

The switcher only manages absent selectors or existing symlinks. It refuses to
replace a regular `config.toml`, because that file may contain personalized
settings. To opt in, preserve that file elsewhere and explicitly replace it with
a symlink before switching. An unsupported or missing executable also leaves the
selector unchanged and makes activation fail rather than claiming success.

A typed `server_not_running` response means the generated variant was selected
and reload is deferred until Herdr starts. Only an `applied` result counts as a
completed live reload. `partial`, `failed`, malformed responses, and other errors
restore the previous selector and fail the enclosing Dreamcoder transaction.

## Development workflow scripts

Repository-owned helpers for a Herdr-based engineering flow. They operate on a
running Herdr server (start one with `herdr`); they never touch live
configuration.

- `scripts/herdr-workspace-dev.sh [PROJECT_DIR] [LABEL]` — creates a workspace
  for a project with three full-screen tabs: `pi` hosting the main agent, `git`
  running `lazygit`, and a plain `shell`. Defaults to the current directory and
  its basename. The root tab is renamed to `pi`, its shell is awaited before the
  agent starts, then the `git` and `shell` tabs are created with
  `herdr tab create` and awaited; `lazygit` runs only after the `git` tab's
  shell is ready. No panes are split.
- `scripts/herdr-review.sh [KIND] [TARGET] [PROJECT_DIR]` — splits the focused
  pane, starts a `reviewer` agent of `KIND` (`pi` by default; any kind Herdr
  supports, e.g. `codex`, `opencode`), prompts it to review the `TARGET` diff
  (`HEAD` by default), waits for it to settle, and prints the review.

Both scripts fail fast with a clear message when `herdr` or `jq` is missing or
when the project directory does not exist. They parse CLI JSON responses with
`jq` and capture pane, tab, and workspace IDs from the responses rather than
predicting them. Shared helpers live in `scripts/herdr-lib.sh`;
`herdr_wait_shell` polls a fresh pane until its shell renders the prompt
(terminal title set) before any command is sent, and `herdr_start_agent` then
starts the agent with a bounded retry, so a busy pane never leaves a lost
`lazygit` launch, an orphaned agent, or a spurious
`agent_pane_busy`/startup-timeout failure. Covered by
`tests/shell/test_herdr_workspace.bats`
and `tests/shell/test_herdr_review.bats`, which drive a fake `herdr` CLI
(including a retry scenario); run them with `bats tests/shell/test_herdr_*.bats`.

## Herdr app cockpit

The Herdr desktop app config lives in `DreamcoderHerdr/.config/herdr-app/`,
symlinked to `~/.config/herdr-app`, so the app reads the working tree live.
The cockpit lives in the `gentle-shell` layout (Gentle Shell Desktop, see
[below](#gentle-shell-desktop-layout)); the old `dreamcoder*` layouts were
folded into it. The cockpit adds:

| Key | Action |
|-----|--------|
| `alt-p` | Toggle the **PRs** panel: open PRs of the focused repo with CI rollup, review state and changed lines (red over 400, the reviewable-size rule). Click a PR to expand its checks, a check to open its CI logs, `↗` to open the PR. Refreshes every minute and notifies when CI settles. |
| `alt-t` | **Verify** the focused repo in the background (`hc run --bg`). The status bar shows the result per space; click it to read the log. |
| `alt-shift-t` | Toggle **auto-verify** for the focused space: verify runs when one of its agents finishes (blocked agents don't count; at most one run per minute). Off by default. |
| `alt-o` | Toggle the **Flow** panel: last 14 days of merged PRs per week, median and p90 open-to-merge lead time, median size and share over 400 lines, and the largest PRs (the ones worth splitting). |
| `alt-e` | Open **Engram recall** for the focused local project. Context loads initially; enter a search and press Enter. Esc closes the read-only overlay. The project is the one Engram recorded for that folder, not the folder's current name, so a renamed checkout still finds its memory. The local Engram HTTP service must already be running; remote spaces are not queried. |
| `alt-s` | **Dispatch** an agent: type a task, pick Claude Code or an explorer, reviewer or verifier role. Claude Code defaults to a new worktree (`hwt`) on a branch derived from the task. Warns from the fourth working agent. |
| `alt-b` | Toggle the **Files** panel |
| `alt-x` | Hide or show the whole right column |
| `alt-n` | Jump to the next blocked agent needing attention (`needs-you.jump`) |
| `alt-a` | Toggle the **Needs you** squad overview (`needs-you.squad`) |
| `alt-c` | Switch to the `gentle-shell` layout (`alt-m` is Herdr's `main`) |
| `ctrl-shift-f` | In-terminal search bar (`terminal.search`, inside focused terminal) |
| `ctrl-shift-a` | Select all terminal text (`terminal.select_all`, inside focused terminal) |
| `ctrl-shift-space` | Open **Vim copy mode** (`dc-copy`, keyboard-only `h/j/k/l`, `v/V/w`, `y` yank) |
| `ctrl-alt-arrows` | Resize focused pane from the keyboard (`pane.resize`) |
| `alt-f2` | Rename focused pane (`pane.rename`, alongside `f2` tab and `shift-f2` space) |
| `alt-shift-[` / `]` | Move focused tab left or right (`tab.move`) |
| `alt-shift-1`…`9` | Jump directly to agent 1…9 in navigation order (`agent.select:1..9`) |
| `Ctrl+click` on `file:line` | Open local code/text paths directly in Neovim at that line/column (`dc-links`) |

All cockpit actions are also registered in the command palette (`ctrl-shift-p`)
under the **Dreamcoder** group. `prs` and `flow` opt into `"focusable": true`
so `pane.go` (`alt-h/j/k/l`) can focus them (`r` refreshes, `h`/`left`/`Esc`
returns to the terminal). `gentle-shell` also exposes **Pane gaps** and
**Unfocused veil** under **Settings › Look**. Because `keys.json` is
customized, Herdr never injects new upstream default bindings on upgrade; add
new defaults manually when upgrading `herdr-app` (current baseline: **v0.1.20**).

The right column is a stack whose default child is the Gentle **inspector**
(changes, todo, agents, jobs, review, session). **Files**, **PRs** and
**Flow** share it: the `dc-panels` buttons in the status bar (or the keys
above) show one, and using it again returns to the inspector. There is no
separate Changes panel — the inspector already lists the files a session
changed. Committing from Herdr is therefore not offered; commit in the
terminal.

The status bar is `gentle-status`, followed by `dc-panels`, the `dc-status`
chip in `compact` mode (Gentle already shows branch and machine) and
`verify`. The chip is the **work-unit budget** — the authored
changed lines on the focused space's branch (additions plus deletions) against
its base, in red past 400. Hover it for the base, the rule and one row per
commit over that base. It measures `git diff <base>...HEAD` plus the
uncommitted and untracked work in that checkout, so the number is what a work
unit would carry if committed now. The base is the first of `main`, `master`,
`origin/HEAD`, `origin/main`, `origin/master` that exists; a repo with none of
them shows no chip rather than a misleading zero. It refreshes every 15
seconds and immediately on a space switch.

Verify runs, in order of precedence: the command in `<repo>/.herdr/verify`,
`make verify`, `make check`, `make lint test`, `make test`, the matching npm
scripts, `python3 -m pytest -q`, `go vet ./... && go test ./...`, or
`cargo test`.

Mods live in `mods/<name>/`. Write `mod.json` with `"place": "none"` before
`main.js`: the first time Herdr sees a mod folder without it, it docks the mod
into the shown layout. Guard `exec`, `hc`, `readTextFile`, and timers with
`if (checking()) return;` so `herdr-app check` runs without side effects, pause
polling timers while `window()?.visible === false`, and never name a dismiss
helper `close()` on a `View` subclass (`View.close(cx)` is Herdr's teardown
hook). Pure helpers (`mods/prs/ci.js`, `mods/verify/detect.js`,
`mods/dispatch/plan.js`, `mods/flow/stats.js`, `mods/dc-status/budget.js`,
`mods/dc-engram/recall.js`, `mods/dc-links/open.js`, `mods/dc-copy/keys.js`) are
tested with `node --test tests/herdr_mods/*.test.mjs`,
which `tests/test_herdr_mods_node.py` runs in the Python suite. Validate a mod
with `herdr-app check ~/.config/herdr-app/mods/<name>` and capture UI frames
with `herdr-app shot`. Local setup notes for agents live in
`DreamcoderHerdr/.config/herdr-app/AGENTS.local.md` (never overwritten by
Herdr).

A mod cannot import files from another mod's folder (`herdr-app check` rejects
it), so a shared one-liner such as `parseGhJson` is repeated per mod and its
copies are tested against each other.

## Gentle Shell Desktop layout

The `gentle-shell` layout and its `gentle-*` mods come from Gentle Shell
([PR #3277](https://github.com/Gentleman-Programming/gentle-shell/pull/3277),
MIT, vendored at `95179bd6db8e4eaa2fe22440e35e5512759f89c0`). It shows each
Gentle Shell session as a chat with the TUI sidebar beside it: header, usage,
todo, subagents, jobs, changes, review and permission modes.

Only the colours differ from upstream. `./scripts/dreamcoder sync` generates
both `dreamcoder-{dark,light}.json` (for `settings.json` and the shipped `main`
layout, via `src/dreamcoder_theme/renderers_herdr.py`) and
`dreamcoder-shell-{dark,light}.json` (for `gentle-shell`, via
`src/dreamcoder_theme/renderers_gentle_shell.py`), and rewrites the colour
tables of every `mods/gentle-*/tokens.js` from
`DreamcoderThemes/dreamcoder/tokens.json`. Never edit those hex
values by hand; `tests/test_herdr_app_theme.py`, `tests/test_gentle_shell_theme.py`, and
`scripts/verify-repo-sync.py` fail on stale or unmapped colours, invalid JSON,
or text below 4.5:1.

| Key (in this layout) | Action |
|-----|--------|
| `ctrl-shift-g` | Gentle palette (upstream `⌘K`) |
| `ctrl-shift-j` | Chat ↔ Terminal (upstream `⌘J`) |
| `ctrl-shift-.` | Stop the session's turn (upstream `⌘.`) |
| `ctrl-shift-i` | Expand or collapse every chat item (upstream `⌘O`) |
| `ctrl-alt-1`…`6` | Inspector tabs: changes, todo, agents, jobs, review, session |

The mods read the per-session snapshots that Gentle Shell's
`gentle-desktop-feed` extension publishes under
`<agentDir>/desktop/sessions/`. That extension ships after Gentle Shell
4.8.0; with an older Gentle Shell the layout opens but lists no sessions.

To update from upstream, copy `herdr/mods/gentle-*` (without the `.md` notes)
and `herdr/layouts/gentle-shell.json`, point the layout `theme` back at
`dreamcoder-shell-light` / `dreamcoder-shell-dark`, and run the sync. A
new upstream colour token makes the sync fail until
`gentle_shell_tokens()` maps it.
