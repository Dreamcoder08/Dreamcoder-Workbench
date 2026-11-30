# ML4W Integration — Profile-Driven Keybinding System

← Back to [docs/README.md](../README.md)

Dreamcoder Workbench integrates with [ML4W](https://ml4w.com) through a modular, profile-driven system.
All machine-specific keybindings live in JSON profiles, avoiding manual editing of ML4W-managed files.
Profiles are compiled into `~/.config/hypr/custom.lua` by the generator and validated in CI.

## Architecture

```mermaid
flowchart LR
    P["DreamcoderProfiles/dreamcoder/<br/>&lt;machine&gt;.json"]
    S["profile.schema.json"]
    GEN["scripts/generate-custom-lua.sh"]
    ORCH["scripts/setup-hyprland.sh"]
    VER["scripts/verify-ml4w-setup.sh"]
    VAL["scripts/validate-ml4w-profiles.py"]
    CUSTOM["~/.config/hypr/custom.lua"]
    TST["tests/ml4w/*.bats"]

    P -->|jq + tmpl| GEN
    S -->|schema| VAL
    S -->|schema| GEN
    GEN -->|validate| VAL
    GEN --> CUSTOM
    ORCH -->|symlinks + generation| CUSTOM
    VER -->|post-reboot| CUSTOM
    TST -->|bats| GEN
    TST -->|bats| ORCH
```

## Workflow

1. **Edit profile**: `DreamcoderProfiles/dreamcoder/<machine>.json`
2. **Generate**: `./scripts/generate-custom-lua.sh --profile <machine>`
3. **Setup**: `./scripts/setup-hyprland.sh --profile <machine>`
4. **Verify (post-reboot)**: `./scripts/verify-ml4w-setup.sh`
5. **Validate (CI)**: `python3 scripts/validate-ml4w-profiles.py --ci`

## Profiles

| Profile           | Machine          | Keybindings                                     |
| ----------------- | ---------------- | ----------------------------------------------- |
| `default`         | Any generic      | Apps, workspaces, focus, theme, blue light      |
| `asus-vivobook15` | ASUS VivoBook 15 | Multimedia F row, brightness, backlight + all of the above |

Profile auto-detection reads **DMI hardware** (`/sys/class/dmi/id/product_name`,
`sys_vendor`) first, then falls back to the hostname. Hostname-only detection
was a bug: hosts named `archlinux` never matched `*asus*`, so the wrong profile
(with no multimedia or brightness binds) was generated silently.

## Binding contract (avoid duplicate binds)

`~/.config/hypr/conf/keybindings/dreamcoder.lua` (the curated ML4W variant) and
the generated `custom.lua` are BOTH loaded by `hyprland.lua`. They must not
define the same key — Hyprland executes ALL matching duplicate binds in
declaration order (e.g. `SUPER + F` fullscreens and immediately unfullscreens).

Per the official ML4W docs, shipped keybinding variations are overwritten on
updates, so custom bindings live in a separate **variant**. `conf/keybinding.lua`
(the selector) points at `dreamcoder.lua` instead of the stock `default.lua`.

- The **profile JSON owns** everything the generator can emit: apps, workspaces,
  focus/move, fullscreen/floating/split, screenshots, theme, hyprsunset, the
  multimedia F row and the keyboard backlight.
- The **`dreamcoder.lua` variant** is restricted to binds the generator
  **cannot** emit: native mouse drag/resize, workspace scroll, window swap,
  group toggle, scratchpad, ML4W actions (wallpaper, power, launcher,
  statusbar) and the XF86* multimedia keys as a hardware fallback.
- The stock `default.lua` stays untouched (defensive fallback if an ML4W
  update resets the selector; it is also curated to avoid duplicate binds).
- `setup-hyprland.sh` re-applies the selector + variant after ML4W updates.

If you add a keybinding, add it to the profile JSON and re-run the generator —
never to `dreamcoder.lua` unless it is a native-only bind.

### Tracking upstream `default.lua` (ML4W 2.17.1)

`dreamcoder.lua` follows upstream `default.lua` minus the profile-owned binds.
The verified release pin and upstream sources are recorded in the
[source manifest](../sources.md). The integration retains the earlier entry
points and ports the 2.17 and 2.17.1 changes:

| Upstream change | In `dreamcoder.lua` |
| --- | --- |
| Standalone power menu (2.16.1) | `SUPER + CTRL + P` runs `ml4w-powermenu toggle`, replacing `qs ipc call power toggle` |
| Launcher selection (2.16.1) | `SUPER + CTRL + RETURN` runs `~/.config/ml4w/scripts/ml4w-launcher`, replacing the compatibility shim `hypr/scripts/launcher.sh` |
| Overview moved to `~/.local/share/quickshell-overview` | `SUPER + Tab` runs `qs -p ~/.local/share/quickshell-overview ipc call overview toggle` |
| `SUPER + ALT + B` statusbar autohide | Ported |
| `SUPER + ALT + D` dock autohide | Ported |
| Reload Dock moved to `SUPER + SHIFT + D` | Not bound — the profile owns that combo (theme toggle) |
| Rewritten AZERTY detection (`fr`, `be`) | Ported; binds the AZERTY keysyms only on AZERTY layouts, since the profile owns the digit workspace binds |
| Wallpaper carousel `SUPER + W` (2.17) | Ported: `ml4w-wallpaper-app --carousel` |
| Hypr App Switcher `ALT + Tab` / `ALT + SHIFT + Tab` (2.17) | Ported: `qs -p ~/.local/share/hypr-app-switcher ipc call app-switcher next` / `prev` |
| Workspace scroll throttle (2.17) | Ported: one workspace per 200 ms, with `binds.pass_mouse_when_bound = false` and `binds.scroll_event_delay = 1`, so a fast wheel does not overshoot or reach the focused window |
| Instant area copy `SUPER + SHIFT + ALT + S` (2.17.1) | Ported: `screenshot.sh --instant-area-copy`; `SUPER + ALT + S` still saves the area |

Waybar and Rofi remain supported, not obsolete: ML4W's statusbar dispatcher
selects Waybar or Quickshell, and `ml4w-launcher` selects Walker or Rofi with a
Rofi fallback when Walker is unavailable. The Waybar theme-switcher binding
remains unchanged. The standalone power-menu command must be installed by the
upstream setup; this repository does not install or start it during tests.

The 2.16+ features (opacity, blur, transparent border, clipboard and audio
output modules) ship only in the Quickshell status bar. To use it, write
`quickshell` to `~/.config/ml4w/settings/statusbar`, create
`~/.config/ml4w/settings/waybar-disabled` (otherwise `ml4w-wallpaper` relaunches
Waybar on every wallpaper change) and set `"bar": {"enabled": true}` in
`~/.config/ml4w-statusbar/config.json`. The theme sync writes the Dreamcoder
palette into every Quickshell `colors.json` copy whose app directory exists
(`~/.config/ml4w/colors`, the settings app, the dock and the power menu;
override with `DREAMCODER_ML4W_COLORS`, a `:`-separated list), and a mode switch
asks both Quickshell instances to reload it (`qs ipc call theme-manager reload`).

Legibility is held at WCAG AA over any wallpaper, measured on the rendered bar:

| Surface | ML4W default | Dreamcoder | Light | Dark |
|---|---|---|---|---|
| Fill opacity (`~/.config/ml4w/settings/quickshell-opacity`) | 50% | `panel_rgba` alpha: 96% / 92% | accent ≥ 6.09:1 | accent ≥ 9.9:1 |
| Empty workspace numbers (`WorkspacesModule.qml`) | 45% | 70% | 2.87 → 6.2:1 | 3.77 → 8.1:1 |
| Overview empty workspace numbers (`OverviewWidget.qml`) | 20% | 60% | 1.46 → 3.8:1 | 1.51 → 4.7:1 |

At 50% the accent falls to 1.7:1 (Light) and 2.0:1 (Dark) over a black or
white wallpaper. The sync writes the opacity from the panel token on every
mode change (override the path with `DREAMCODER_ML4W_QS_OPACITY`), so the
sidebar's Opacity slider is reset on the next sync. `apply-ml4w-hooks.sh`
raises the empty workspace opacity in the ML4W module; an upgrade restores 45%,
so re-run it (or `dreamcoder repair`). Override the module path with
`ML4W_QS_WORKSPACES`.

Tray icons come from the applications, not from the palette. Quickshell
resolves their names with `QS_ICON_THEME`; when it is unset, `ml4w-autostart`
falls back to the GTK icon theme (`breeze`, dark glyphs), so symbolic icons such
as nm-applet's wifi drop to 1.38:1 on the Dark bar. `custom.lua` exports
`QS_ICON_THEME=breeze-dark`: light glyphs reach 20.5:1 on the Dark bar and
7.0:1 on the accent chip that the tray draws behind icons in Light. It takes
effect on the next login. To apply it now, restart `qs` from that environment.

The app switcher (ALT+Tab) and the overview (SUPER+Tab) are separate Quickshell
configs with their own colour sources, both written by matugen from the
wallpaper. The sync now owns them, and `apply-ml4w-hooks.sh` disables their
matugen templates:

| Surface | File | Sync target (override) |
|---|---|---|
| App switcher accent | `~/.config/ml4w/colors/{primary,secondary,onsurface,onprimary}` | `ml4w_color_roles` (`DREAMCODER_ML4W_COLOR_ROLES`, a directory) |
| Overview palette | `~/.local/share/quickshell-overview/common/Appearance.colors.qml` | `quickshell_overview_colors` (`DREAMCODER_QS_OVERVIEW_COLORS`) |

The overview numbers are large text, so the target is 3:1, not 4.5:1. They stay
a watermark behind window previews. The hook rewrites `OverviewWidget.qml`
(override with `ML4W_QS_OVERVIEW`), and an overview update restores 20%, so
re-run `apply-ml4w-hooks.sh` after updating.

`tests/ml4w/keybindings_variant.bats` fails on any new collision between the
variant and the profile; there are no exceptions. The profile owns
`SUPER + SHIFT + arrows` (move window), so the variant's keyboard resize sits on
`SUPER + CTRL + arrows` instead of ML4W's upstream `SUPER + SHIFT + arrows`.

## hyprctl dispatch is broken on Hyprland 0.55+ — native dispatchers used

Hyprland's Lua config parses `hyprctl dispatch <arg>` as Lua
(`hl.dispatch(<arg>)`), so legacy shell commands like
`hyprctl dispatch workspace 2` fail at runtime with a syntax error — the bind
appears registered but does nothing. `generate-custom-lua.sh` therefore
translates the following `hyprctl dispatch` commands in profiles to native
`hl.dsp.*` dispatchers:

| Shell command           | Native Lua dispatcher                                |
| ----------------------- | ---------------------------------------------------- |
| `hyprctl dispatch workspace N`     | `hl.dsp.focus({ workspace = N })`          |
| `hyprctl dispatch movetoworkspace N` | `hl.dsp.window.move({ workspace = N })`  |
| `hyprctl dispatch killactive`      | `hl.dsp.window.close()`                    |
| `hyprctl dispatch fullscreen 1`    | `hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" })` |
| `hyprctl dispatch togglefloating`  | `hl.dsp.window.float({ action = "toggle" })` |
| `hyprctl dispatch togglesplit`     | `hl.dsp.layout("togglesplit")`             |
| `hyprctl dispatch movefocus <dir>` | `hl.dsp.focus({ direction = "<dir>" })`    |
| `hyprctl dispatch movewindow <dir>`| `hl.dsp.window.move({ direction = "<dir>" })` |

Any other command still falls back to `hl.dsp.exec_cmd(...)`.

## Upgrade-proof hooks: Dreamcoder hooks live in Dreamcoder-owned files

ML4W upgrades overwrite every file ML4W ships (`hyprland.lua`, the
`ml4w-wallpaper` runner, shipped keybinding variants). A line injected into
one of those files silently disappears on the next upgrade. The rule:

- **Put hooks in files ML4W never ships.** `custom.lua` (generated from the
  profile) loads `dreamcoder-colors`; `hyprland.lua` already requires
  `custom.lua` when it exists, so nothing is injected into `hyprland.lua`.
  The sync writes `~/.config/hypr/dreamcoder-colors.lua` with the active mode
  (override with `DREAMCODER_HYPR_DC_COLORS`). It used to be a symlink flipped
  to per-mode copies that were never regenerated, so Light loaded a retired
  palette; the sync replaces that symlink with a regular file.
  `dreamcoder doctor` accepts the loader from `custom.lua` (a legacy require in
  `hyprland.lua` is still recognised).
- **When a hook must live in an ML4W file, make it re-appliable.**
  `scripts/apply-ml4w-hooks.sh` appends the wallpaper hook to
  `~/.config/ml4w/scripts/ml4w-wallpaper` (the runner ML4W 2.17's Quickshell
  wallpaper selector and carousel call with `$IMAGE_PATH`) between
  `# >>> Dreamcoder wallpaper hook >>>` markers. Each run replaces the block, so
  re-running it after an ML4W upgrade restores the hook without duplicates.
  At 2.17 the runner writes its `current_wallpaper` cache only when theming
  runs and accepts `--transition TYPE`; the hook writes that same cache file
  itself, so `--skip-theming` still leaves it current.
- **The GTK theme listener is hooked the same way.** ML4W 2.17 runs
  `~/.config/ml4w/listeners/gtk-theme-switcher.sh`, which watches
  `~/.config/gtk-3.0/settings.ini`. Dreamcoder's own light/dark switch writes
  that file, so the listener then runs Matugen over the wallpaper and
  overwrites Dreamcoder's colour files (`waybar/colors.css`, `hypr/colors.lua`,
  `hypr/colors.conf`, rofi colours) before reloading Quickshell, Waybar, GTK and
  swaync. `scripts/apply-ml4w-hooks.sh` inserts a block between
  `# >>> Dreamcoder listener hook >>>` markers right after each Matugen call.
  The block runs `scripts/dreamcoder sync` synchronously
  (`DREAMCODER_THEME_MODE` taken from the branch's `matugen -m dark|light`, or
  read from `settings.ini` when the call has no `-m`; `DREAMCODER_WRITE_REPO=0`;
  streams to
  `~/.cache/dreamcoder/ml4w-listener-sync.log`, 120 s timeout), so the reloads
  that follow pick up Dreamcoder colours. The sync never writes `settings.ini`,
  so the listener cannot loop. When the file changes, the running listener is
  restarted with `~/.config/ml4w/listeners.sh --restart gtk-theme-switcher`
  (it keeps the body it parsed at start). A listener without a Matugen call is
  left untouched with a warning; a missing listener is skipped. Override the
  paths with `ML4W_GTK_LISTENER` and `ML4W_LISTENERS_SCRIPT`.
- **Matugen no longer writes Dreamcoder's files.** Restoring colours after Matugen is a
  race: Matugen rewrites `hypr/colors.conf`, `hypr/colors.lua`, `waybar/colors.css`,
  `rofi/colors.rasi` and, through a symlink into Waybar, `swaync/colors.css` on every
  wallpaper or mode change, and a late write beats the restore. It also rewrites the four
  Quickshell `colors.json` copies (`colorsjson`, `ml4w_dotfiles_settings`, `ml4w_dock`,
  `ml4w_powermenu`). The hook comments out those nine `[templates.*]` sections in
  `~/.config/matugen/config.toml` with a `#dreamcoder-off# `
  prefix (idempotent; the result is validated as TOML before it is written). Every other
  template (kitty, btop, GTK, the overview, ...) keeps running. An ML4W upgrade restores the
  stock file, so re-run `./scripts/apply-ml4w-hooks.sh` (or `dreamcoder repair`). To undo by
  hand: `sed -i 's/^#dreamcoder-off# //' ~/.config/matugen/config.toml`. Override the path
  with `MATUGEN_CONFIG`.
- **waypaper is optional.** ML4W 2.17 does not install it; its
  `post_command` is hooked only when `~/.config/waypaper/config.ini` exists.
- **Colour files may be regular files.** ML4W 2.17 ships
  `~/.config/hypr/colors.lua` / `colors.conf` as regular files and the theme
  sync writes Dreamcoder colours through them (it only re-points files that are
  already symlinks). `doctor.sh` and `verify-ml4w-setup.sh` accept either a
  symlink into a Dreamcoder variant or a regular file whose bytes match a
  `DreamcoderThemes/dreamcoder/hypr-colors-*` variant.

After every ML4W upgrade:

```bash
./scripts/dreamcoder repair           # restore the links the ML4W installer re-points
./scripts/generate-custom-lua.sh      # custom.lua (keybinds + colour loader)
./scripts/apply-ml4w-hooks.sh         # re-hook the wallpaper runner + GTK listener
./scripts/dreamcoder sync             # rewrite colors.lua / colors.conf
./scripts/verify-ml4w-setup.sh
```

The ML4W installer re-points `~/.bashrc`, `~/.zshrc`, `~/.config/fish`,
`~/.config/kitty` and `~/.config/fastfetch` into its own profile and keeps no
backup of the links it replaces. `dreamcoder repair` moves those links to
`~/.local/share/dreamcoder/install-conflicts/` and restows the Dreamcoder
packages.

## What setup-hyprland.sh does

1. **Symlinks** wlogout + swaync `colors.css` → `../waybar/colors.css`
   (inside `~/.config`, a single theme toggle point). Regular files are backed
   up before linking; existing incorrect links are repaired and current links
   remain unchanged. `--dry-run` previews the same target without writing.
2. **Generates** `custom.lua` from JSON profile via `generate-custom-lua.sh`
3. **Installs** toggle script (`dreamcoder-toggle-theme.sh`) to `~/.config/hypr/scripts/`
4. **Routes** the optional `~/.config/ml4w/scripts/ml4w-network` menu through
   `~/.local/bin/dreamcoder-nmtui`, installed first. Only the two bare `nmtui`
   calls in a recognized NetworkManager start/check script (the legacy body or
   the ML4W 2.16 to 2.17.1 body) are replaced; comments and formatting remain
   intact. Custom scripts, symlinks and conflicting launchers are skipped with a
   warning; a stow link that resolves to the repository launcher is the managed
   install and is accepted. The original route is backed up to
   `ml4w-network.bak` only when patched; existing backups are preserved.
   Re-running setup repairs a missing launcher without rewriting an already
   patched route. Re-run setup after an ML4W upgrade to restore the route.
   `--dry-run` previews this installation without writes or network actions.
5. **Applies** ML4W hooks (wallpaper, theme regeneration)
6. **Reloads** Hyprland

## Theme Toggle

| Shortcut            | Action                             |
| ------------------- | ---------------------------------- |
| `SUPER + SHIFT + D` | Toggle light/dark theme |
| `SUPER + SHIFT + U` | Activate blue light filter (4000K) |
| `SUPER + SHIFT + I` | Deactivate blue light filter       |

## Testing

```bash
# Run all ML4W integration tests
bats tests/ml4w/*.bats

# Validate all profiles against schema
python3 scripts/validate-ml4w-profiles.py --ci

# Dry-run without system changes
./scripts/setup-hyprland.sh --profile default --dry-run
./scripts/generate-custom-lua.sh --profile default --dry-run
```

## File Layout

```
scripts/
├── generate-custom-lua.sh    # JSON → custom.lua generator with --validate
├── setup-hyprland.sh         # Idempotent orchestrator (symlinks + generation + hooks)
├── verify-ml4w-setup.sh      # Post-reboot health verification
└── validate-ml4w-profiles.py  # Schema + convention validation with --ci flag

ml4w_assets/
└── hypr/
    ├── custom.lua.tmpl        # Lua template for keybinding generation
    └── scripts/
        └── dreamcoder-toggle-theme.sh  # Theme toggle script

DreamcoderProfiles/dreamcoder/
├── profile.schema.json        # JSON Schema for machine profiles
├── default.json               # Default profile (theme toggle + blue light)
└── asus-vivobook15.json       # ASUS VivoBook 15 profile (all Fn keys)

tests/ml4w/
├── apply_ml4w_hooks.bats      # wallpaper + GTK listener hooks (ML4W 2.17.1 fixtures)
├── args.bats                  # script argument handling
├── generate_custom_lua.bats   # generator, incl. the dreamcoder-colors loader
├── keybindings_variant.bats   # dreamcoder.lua vs ML4W 2.17.1 and the profile
├── ml4w_managed.bats          # ML4W ownership + colour-file predicates
├── nmtui_route.bats           # safe optional network-menu route installation
├── setup_hyprland.bats        # orchestrator
├── profile_validation.bats    # JSON profiles
└── waybar_override.bats       # Waybar accent override

tests/fixtures/ml4w/
├── capture-keybindings.lua    # recording Hyprland stub for the variant
├── gtk-theme-switcher-2.17.1  # upstream listener at tag 2.17.1 (f67f081)
├── matugen-config-2.17.1.toml # upstream Matugen config at tag 2.17.1
└── ml4w-wallpaper-2.17.1      # upstream runner at tag 2.17.1
```
