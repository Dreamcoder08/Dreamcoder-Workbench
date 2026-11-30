# Dreamcoder Workbench Theme System

## Choose a mode or regenerate

From the repository root, activate the Python environment described in [INSTALL.md](../../INSTALL.md), then choose the operation you need:

```bash
./scripts/dreamcoder dark  # or light: activate a mode
./scripts/dreamcoder sync  # regenerate using the selected active mode
```

Mode activation prepares and validates the theme, persists the choice, writes configurations and invokes reload adapters. Sync regenerates palette tokens and writes live targets and, by default, repository outputs; it can also update selectors and the Bat cache. Both can affect your existing configuration. Inspect changes and reload or restart applications where needed. Neither operation installs applications or their configuration. For the desktop installation and recovery path, see [INSTALL.md](../../INSTALL.md).

`dreamcoder-theme` is the installed control CLI: its parser offers `theme apply dark` and `theme apply light`, but no `sync` command. Use the repository wrapper above for sync. `DREAMCODER_THEME_MODE=light` or `dark` selects sync's mode; otherwise it uses the persisted live mode, then dark. `DREAMCODER_WRITE_REPO=0` skips repository theme outputs, not live configuration writes. `DREAMCODER_WRITE_LIVE=0` runs a repo-only sync: it writes every repository variant and active mirror and touches nothing under `$HOME` (no live configurations, Bat cache, Orca settings or reloads). Setting both to `0` is rejected because nothing would be written.

## Generated active mirrors

Files that hold only the current mode's palette are generated, not versioned. Each one is gitignored at its exact path, for example `DreamcoderShell/.config/starship.toml`, `DreamcoderGhostty/.config/ghostty/themes/dreamcoder`, `DreamcoderKitty/.config/kitty/colors-dreamcoder.conf` and `DreamcoderThemes/*-dreamcoder.*`; the `.gitignore` block lists them all. Their `-dark` and `-light` variants stay tracked. Sync rewrites every active mirror at the same path, so stow links, sourced snippets and copy-style installs keep working, and switching between Light and Dark leaves `git status` unchanged.

A fresh clone has no active mirrors until the first sync. Generate them before stowing:

```bash
DREAMCODER_WRITE_LIVE=0 ./scripts/dreamcoder sync
```

Hand-maintained configurations select a mode-independent name: Ghostty's `config` uses `theme = dreamcoder` and Zellij's `config.kdl` uses `theme "dreamcoder"`. The generated `themes/dreamcoder` (Ghostty) and `themes/dreamcoder.kdl` (Zellij) carry the active mode. Mode activation records the applied mode in `$XDG_STATE_HOME/dreamcoder/theme-mode` (default `~/.local/state/dreamcoder/theme-mode`); when that file is missing, the legacy `terminal.default_mode` value in the tracked `settings.json` is used. Activation no longer writes `settings.json`.

## Architecture

```text
tokens.json → generate-palette-tokens.py → palette_tokens.py
            → palette and renderers → sync writers → live and repository outputs
```

Semantic roles are derived from canonical tokens; optional wallpaper adaptation can modify the active palette. The coverage declaration and registry in `src/dreamcoder_theme/sync.py` describe rendered consumers, not proof that every application is installed or tested on every platform.

## Canonical tokens

Single source of truth: [`DreamcoderThemes/dreamcoder/tokens.json`](../../DreamcoderThemes/dreamcoder/tokens.json)

The user-facing modes are **dark** and **light**. The token data also contains an internal legacy variant. Dark's `surface_policy` permits pure black only for the canvas; functional
and scrollable surfaces use the near-black ladder (`surface0`–`surface3`) to
reduce OLED smear.

| Layer       | Examples                                                       |
| ----------- | -------------------------------------------------------------- |
| Surfaces    | `bg`, `bg_soft`, `surface0`–`surface3`                         |
| Text        | `text`, `text_heading`, `muted`, `subtle`, `comment`           |
| Brand       | `accent`, `accent_2`, `link`, `link_hover`                     |
| Feedback    | `error`, `warning`, `success`, `info`, `diagnostic`            |
| On-colors   | `on_surface`, `on_accent`, `on_error`, `on_focus`              |
| Interaction | `selection_bg`, `selection_fg`, `hover`, `pressed`, `disabled` |
| Chrome      | `border`, `border_ui`, `border_hi`, `focus`, `panel_rgba`      |

## Regenerating themes

After editing `tokens.json`:

```bash
python scripts/generate-palette-tokens.py  # write generated palette_tokens.py
python scripts/generate-dark-css.py         # write dreamcoder-dark.css variables
./scripts/dreamcoder sync                  # write live and repository outputs
python scripts/verify-theme-health.py      # check theme health
```

CI or local drift checks can use:

```bash
python scripts/generate-palette-tokens.py --check
python scripts/generate-dark-css.py --check
```

## Bat compiled cache

`dreamcoder sync` checks Bat's compiled cache after all theme source and variant
writes. Missing `themes.bin` or `syntaxes.bin`, or theme sources newer than either
binary, trigger `bat cache --build`; an up-to-date cache is left unchanged.
`BAT_THEME_DIR` selects the sources (default: `$XDG_CONFIG_HOME/bat/themes`, or
`~/.config/bat/themes`). `BAT_CACHE_PATH` selects the compiled cache (default:
`$XDG_CACHE_HOME/bat`, or `~/.cache/bat`). Builds ignore user Bat options by setting
`BAT_CONFIG_PATH` to the null device. Bat is optional: when it is absent, sync
continues without compiling. A build failure stops sync with a diagnostic and
paths to check before retrying; generated theme sources remain available.

## Pi and Gentle Shell

`dreamcoder light`, `dreamcoder dark`, and `dreamcoder sync` generate the same
`dreamcoder` theme for Pi and Gentle Shell and select it in each agent's
`settings.json`. These commands retain wallpaper adaptation when enabled;
unrelated settings are preserved.

- Pi defaults to `~/.pi/agent`. `PI_CODING_AGENT_DIR` takes precedence over the
  legacy `PI_AGENT_DIR`; `PI_THEME` and `PI_SETTINGS` override their respective
  Pi destinations.
- Gentle Shell defaults to `~/.gentle-shell/agent`. `GENTLE_SHELL_HOME` overrides
  that agent directory, including when it points to the Pi agent directory.
- Each active `themes/dreamcoder.json` is a regular generated file. Legacy
  symlinks are replaced without modifying their repository variant targets.
- Theme selection is the pair `dreamcoder-light/dreamcoder-dark`, so Pi follows
  the terminal appearance and switches live when the terminal reports a change.
  `themes/dreamcoder-dark.json` and `themes/dreamcoder-light.json` declare their
  own filename as `name` and the matching `appearance`; the stable
  `themes/dreamcoder.json` keeps `name: dreamcoder` for manual `--use-theme`
  selection.

The theme-only helper `DreamcoderPi/.pi/agent/scripts/pi-theme.sh` uses the same
validation and destination rules but always generates canonical, non-adaptive
colors, even with inherited `DREAMCODER_ADAPTIVE=1` and a wallpaper. It disables
adaptation only for its own generation process so Matugen cannot run templates
that change unrelated desktop files; normal theme commands remain adaptive.
Running sessions can reload the active user theme when supported; restart a
session if it retains its previous theme selection.

## GTK and Qt

Each mode writes its own named-colour sheet into `~/.config/gtk-3.0` and
`~/.config/gtk-4.0` (`dreamcoder-dark.css` or `dreamcoder-light.css`) and owns a
managed import of it in each `gtk.css`. The sheet holds `@define-color` lines
only; it is not a widget stylesheet. The import comes after Matugen's
`colors.css` and redefines every name in it, so libadwaita apps keep the
Dreamcoder identity in both modes instead of following the wallpaper.

Measured reach (headless GTK 3.24.52, GTK 4.22.5, libadwaita 1.9):

- libadwaita applications adopt the Dark names, so their windows, headers and
  controls follow the palette.
- Plain GTK 3 applications and GTK 4 applications that do not use libadwaita
  keep the colours of their active GTK theme. A `@define-color` name resolves
  inside the sheet that defines it, so an import-only sheet never overrides the
  widget styles those applications already set.
- Qt applications read the mode's qt6ct palette (`dreamcoder-dark.conf` or
  `dreamcoder-light.conf`, 21 ARGB roles per state) and are not affected by the
  GTK sheets.

Ownership is reversible. The canonical file, the managed import and an
ownership record (`gtk3-ownership.json` for Dark, `gtk3-light-ownership.json`
for Light, likewise for gtk4) change together. A mode switch first releases the
other mode's import, restoring the bytes it inserted, and then owns its own, so
`gtk.css` always holds exactly one managed import. Override the Light paths with
`DREAMCODER_GTK3_LIGHT_CANONICAL`, `DREAMCODER_GTK3_LIGHT_STATE` and the `GTK4`
equivalents. Qt follows the same contract: each mode owns `color_scheme_path`
and `custom_palette` in `qt6ct.conf`, pointing at `colors/dreamcoder-dark.conf`
or `colors/dreamcoder-light.conf` (`qt6ct-ownership.json` /
`qt6ct-light-ownership.json`; override with `DREAMCODER_QT6CT_LIGHT_CANONICAL`
and `DREAMCODER_QT6CT_LIGHT_STATE`). Qt applications read the palette when they
start, so running ones keep the previous mode until restarted.

Growing this coverage to plain GTK 3 and non-Adw GTK 4 would require explicit
widget rules in `gtk-dark.css`. That is a visible design change, not a
documentation gap.

## Quality gates

Use the [Dark state validation reference](dark-theme-validation.md) for cross-application checks, repeatable capture scenarios and limits of generated-color evidence.

- WCAG 2.2: body text ≥ 4.5:1 (main text ≥ 7:1)
- APCA: body Lc ≥ 75 light / ≥ 50 dark; `on_accent` Lc ≥ 54 on filled accent
- CI validates **both** light and dark Kitty, Starship, Ghostty, Waybar, Hypr, Rofi, Btop, Dunst, Fzf

## Design decisions

- **brand alias** = indigo `#6366F1`; the runtime `accent` is a lighter accessible role where filled controls must pass the existing WCAG/APCA gates
- **focus** = blue `#3B82F6`, kept distinct from brand and diagnostic colors
- **border aliases** = `#12121A` (subtle) and `#1F1F2B` (medium); significant runtime borders remain brighter because the non-text contrast gate is not weakened
- **generated CSS** = [`dreamcoder-dark.css`](../../DreamcoderThemes/dreamcoder/dreamcoder-dark.css), sourced only from `tokens.json`
- **stable Dark identifiers** = `dreamcoder-dark.css` and `:root[data-theme="dark"]`; OLED compatibility naming is retired, and OLED behavior remains a surface policy of Dreamcoder Dark rather than a separate mode
- **adaptive/matugen** may tint surfaces but identity tokens win per `CLAUDE.md`

## Adding new targets

Follow the renderer and testing workflow in [Contributing](../../CONTRIBUTING.md), under “Add or change a theme renderer”. Review target-specific output and application behavior separately from generation.

## Zen and Obsidian

Both apps switch between light and dark themselves, so each gets one file that
carries both Dreamcoder palettes:

- **Zen:** every profile listed in `~/.zen/profiles.ini` gets
  `chrome/dreamcoder.css`. It sets Zen's colour variables and paints the frame
  (`#zen-browser-background`, `#zen-toolbar-background`) with `light-dark()`, so
  it follows the system mode. `userChrome.css` imports it first, and `user.js`
  enables `toolkit.legacyUserProfileCustomizations.stylesheets`. Zen loads it on
  the next start.
- **Obsidian:** every vault in `~/.config/obsidian/obsidian.json` gets the
  `dreamcoder` snippet (`.theme-dark` and `.theme-light`). It is enabled in
  `appearance.json`, and the base theme is set to `system`.

Before the first change, `user.js`, `userChrome.css` and `appearance.json` are
copied to `*.dreamcoder-backup`. To revert an app, restore those backups and
delete `chrome/dreamcoder.css` or `snippets/dreamcoder.css`. Override the
targets with `DREAMCODER_ZEN_PROFILES` and `DREAMCODER_OBSIDIAN_VAULTS`
(`os.pathsep`-separated; empty disables).

## SDDM login screen

The login screen runs before any session and its theme lives in root-owned
paths, so the sync does not touch it. Install it once with:

```bash
./scripts/install-sddm-theme.sh            # Dreamcoder Dark (default)
./scripts/install-sddm-theme.sh --mode light
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/dreamcoder  # preview
```

The script renders `theme.conf` and `metadata.desktop` from `tokens.json`
(`python -m dreamcoder_theme.sddm_theme`), links the QML of
[sddm-astronaut-theme](https://github.com/Keyitdev/sddm-astronaut-theme) into
`/usr/share/sddm/themes/dreamcoder`, and sets `[Theme] Current=dreamcoder` in
`/etc/sddm.conf` (it wins over `/etc/sddm.conf.d/`). The card sits on the plain
`bg` canvas in JetBrainsMono Nerd Font, with no wallpaper or blur, and every
text colour keeps WCAG AA (`tests/test_sddm_theme.py`). Rerun it after changing
tokens. The first run copies `/etc/sddm.conf` to `/etc/sddm.conf.dreamcoder-backup`;
`--uninstall` restores it and removes the theme.
`./scripts/dreamcoder doctor` warns when the installed `theme.conf` no longer
matches either mode, which happens after a token change.

## Google Chrome

```bash
./scripts/install-chrome-theme.sh            # Dark accent #A5B4FC (default)
./scripts/install-chrome-theme.sh --mode light
./scripts/install-chrome-theme.sh --uninstall
```

The script sets the "Customize Chrome" colour (`browser.theme.user_color2`) of
every profile in `~/.config/google-chrome/Local State` to the mode's accent.
Chrome builds its light and dark palettes from that seed and keeps following
the system mode. The managed `BrowserThemeColor` policy is not used: on Chrome
158 it painted the frame with the seed itself and stayed light in Dark mode.
Chrome rewrites its preferences on exit, so the script refuses to run while
Chrome is open. The first run copies each `Preferences` to
`Preferences.dreamcoder-backup`; `--uninstall` restores them.
`./scripts/dreamcoder doctor` warns when a seeded profile no longer carries a
Dreamcoder accent (after a token change, or a colour picked in Chrome).
