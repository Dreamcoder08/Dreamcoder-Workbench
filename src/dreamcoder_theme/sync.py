"""Orchestrate Dreamcoder theme generation."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NamedTuple

from .bat_cache import BatCacheError, ensure_bat_cache
from .herdr_contract import SUPPORTED_PROFILES, HerdrProfile
from .opencode_colors import update_opencode_agent_colors
from .palette import (
    adaptive_palette,
    load_guardrails,
    load_variants,
    validate_palette,
)
from .palette_tokens import VARIANTS as DEFAULT_VARIANTS
from .renderers import (
    antigravity_content,
    bat_content,
    btop_content,
    cava_content,
    claude_code_theme_content,
    codex_tmtheme_content,
    delta_content,
    dunst_content,
    firefox_content,
    fzf_content,
    gentle_shell_theme_content,
    gentle_tokens_js_content,
    ghostty_content,
    gtk_content,
    herdr_app_theme_content,
    herdr_content,
    hypr_colors_conf_content,
    hypr_colors_lua_content,
    hypr_content,
    hyprtoolkit_content,
    kitty_content,
    kitty_ui_content,
    lazygit_content,
    ls_colors_content,
    ml4w_color_roles_content,
    ml4w_colors_json_content,
    ml4w_quickshell_opacity_content,
    nvim_content,
    nvim_dispatcher_content,
    obsidian_content,
    obsidian_snippet_content,
    opencode_content,
    pi_theme_content,
    qt6ct_content,
    quickshell_overview_colors_content,
    readme_content,
    rofi_content,
    rofi_matugen_content,
    starship_content,
    tmux_content,
    warp_content,
    waybar_content,
    waybar_matugen_content,
    zellij_content,
    zen_dreamcoder_content,
    zsh_syntax_content,
)
from .renderers_orca import sync_orca_theme
from .settings import (
    ROOT,
    adaptive_enabled,
    theme_mode,
    theme_paths,
    write_live_enabled,
    write_repo_enabled,
)
from .writers import (
    cleanup_opencode_themes,
    ensure_codex_theme_config,
    ensure_kitty_ui_include,
    ensure_pi_theme_settings,
    update_ghostty_theme,
    update_warp_settings,
    update_zellij_config,
    valid_starship,
    write_if_changed,
    write_opencode_tui,
    write_variant_files,
)
from .writers_gtk_qt import _same_file, update_gtk_import, update_qt_palette

TOOLKIT_TARGETS = ("gtk3", "gtk4", "qt6ct")
TOOLKIT_KINDS = ("config", "canonical", "state", "light_canonical", "light_state")
# The GTK writers treat "dark" as "own this import" and "light" as "release it".
_OWN, _RELEASE = "dark", "light"


def toolkit_paths(paths: Any) -> list[Path]:
    """All optional config/asset/state paths, including currently absent files."""
    return [
        path
        for target in TOOLKIT_TARGETS
        for kind in TOOLKIT_KINDS
        if (path := getattr(paths, f"{target}_{kind}", None)) is not None
    ]


def preflight_toolkit_paths(paths: Any) -> None:
    """Reject aliases before ANY pipeline write, not merely selector mutation."""
    candidates = toolkit_paths(paths)
    other = [
        value
        for name, value in vars(paths).items()
        if isinstance(value, Path)
        and name not in {f"{target}_{kind}" for target in TOOLKIT_TARGETS for kind in TOOLKIT_KINDS}
    ]
    from .core import settings_path

    other += [
        settings_path(),
        *(
            paths.bat_theme_dir / name
            for name in (
                "Dreamcoder.tmTheme",
                "Dreamcoder-Dark.tmTheme",
                "Dreamcoder-Light.tmTheme",
            )
        ),
    ]
    # CLI bridge flips can expose a different referent before active writes.
    for bridge, template in (
        (paths.kitty, "colors-dreamcoder-{mode}.conf"),
        (paths.kitty_ui, "dreamcoder-ui-{mode}.conf"),
        (paths.waybar_matugen, "colors-{mode}.css"),
        (paths.rofi_matugen, "colors-{mode}.rasi"),
        (paths.hypr_colors_lua, "colors-{mode}.lua"),
        (paths.hypr_colors_conf, "colors-{mode}.conf"),
    ):
        if bridge.is_symlink():
            other.extend(bridge.parent / template.format(mode=mode) for mode in ("dark", "light"))
    for index, path in enumerate(candidates):
        if not path.is_absolute() or any(ord(c) < 32 for c in str(path)):
            raise ValueError(f"{path}: toolkit paths must be absolute without control characters")
        for right in candidates[index + 1 :] + other:
            if _same_file(path, right):
                raise ValueError(f"Toolkit path collision: {path} and {right} must be distinct")
    for target in TOOLKIT_TARGETS:
        config, canonical, state = (
            getattr(paths, f"{target}_{kind}") for kind in ("config", "canonical", "state")
        )
        if all(path is None for path in (config, canonical, state)):
            continue
        if any(path is None for path in (config, canonical, state)):
            raise ValueError(f"{target}: config/canonical/state paths must be supplied together")
        if state.is_symlink():
            raise ValueError(f"{state}: ownership state must not be a symlink")
        protected = [
            parent / name
            for parent in (config.parent, config.resolve().parent)
            for name in ("colors.css", "settings.ini")
        ]
        if any(
            path.name in {"colors.css", "settings.ini"}
            or path.resolve().name in {"colors.css", "settings.ini"}
            or any(_same_file(path, source) for source in protected)
            for path in (config, canonical, state)
        ):
            raise ValueError(f"{target}: Matugen colors.css and GTK settings.ini are protected")
        if config.is_symlink() and not config.exists():
            raise ValueError(f"{config}: dangling config symlink")


def sync_toolkit_targets(paths: Any, active: dict[str, str], mode: str) -> dict[str, bool]:
    """Conditional Dark overlays and Light release; caller owns I/O rollback.

    Existing config or an explicit CONFIG environment override opts in. State
    always opts in, even after config deletion, so ownership cannot be ignored.
    """
    if mode not in {"dark", "light"}:
        raise ValueError("Only dark/light modes are supported")
    preflight_toolkit_paths(paths)
    changed = {}
    for target in TOOLKIT_TARGETS:
        config, canonical, state = (
            getattr(paths, f"{target}_{kind}") for kind in ("config", "canonical", "state")
        )
        if config is None:
            continue
        light_canonical = getattr(paths, f"{target}_light_canonical", None)
        light_state = getattr(paths, f"{target}_light_state", None)
        opted_in = bool(os.environ.get(f"DREAMCODER_{target.upper()}_CONFIG"))
        if not (
            config.exists()
            or state.exists()
            or (light_state is not None and light_state.exists())
            or opted_in
        ):
            continue
        renderer = qt6ct_content if target == "qt6ct" else gtk_content
        writer = update_qt_palette if target == "qt6ct" else update_gtk_import
        if light_canonical is not None and light_state is not None:
            changed.update(
                _sync_mode_overlay(
                    target,
                    renderer,
                    writer,
                    (config, canonical, state, light_canonical, light_state),
                    active,
                    mode,
                )
            )
            continue
        if mode == "dark":
            changed[f"{target}_canonical"] = write_if_changed(canonical, renderer(active))
        changed[target] = writer(config, canonical, state, mode)
    return changed


def _sync_mode_overlay(
    target: str,
    renderer: Callable[[dict[str, str]], str],
    writer: Callable[[Path, Path, Path, str], bool],
    toolkit: tuple[Path, Path, Path, Path, Path],
    active: dict[str, str],
    mode: str,
) -> dict[str, bool]:
    """Own the active mode's toolkit selection, releasing the other mode's first.

    ``toolkit`` is (config, dark canonical, dark state, light canonical, light
    state). Release runs only for a mode that holds ownership state: the GTK
    writer rejects a managed marker it does not own, and the marker then
    belongs to the other mode. Releasing first restores the user's original
    selection, so the active mode owns exactly one import (GTK) or palette
    selection (Qt).
    """
    config, dark_canonical, dark_state, light_canonical, light_state = toolkit
    canonical, state = (
        (dark_canonical, dark_state) if mode == "dark" else (light_canonical, light_state)
    )
    other_canonical, other_state = (
        (light_canonical, light_state) if mode == "dark" else (dark_canonical, dark_state)
    )
    released = other_state.exists() and writer(config, other_canonical, other_state, _RELEASE)
    asset = write_if_changed(canonical, renderer(active))
    owned = writer(config, canonical, state, _OWN)
    key = target if mode == "dark" else f"{target}_light"
    return {f"{key}_canonical": asset, target: bool(released or owned)}


class ThemeGateError(RuntimeError):
    """Raised by ``prepare()`` when the dual gate or coverage assertion fails.

    Carries the structured failure list (metric/mode/pair/measured/
    threshold for WCAG+APCA, or the coverage problems) and renders the
    fail-closed message main() and the CLI handler surface. It is raised
    before any writer, selector, or settings mutation (R4/R8, design §4/§8).
    """

    def __init__(self, errors: Sequence[str], *, kind: str = "Theme gate failed") -> None:
        self.errors = tuple(errors)
        super().__init__(
            f"{kind} — no writes performed:\n" + "\n".join(f"  - {error}" for error in errors)
        )


@dataclass(frozen=True)
class PreparedSync:
    """Immutable result of validation-first preparation (design §4, ADR-004).

    ``prepare()`` produces this with ZERO filesystem writes: the validated
    active palette, the dark/light render-variant map, the frozen
    36-consumer coverage declaration, and the in-memory render of every
    coverage consumer. The caller (``main()`` or the CLI activation
    transaction) owns the commit.
    """

    mode: str
    active: dict[str, str]
    variants: dict[str, dict[str, str]]
    coverage: tuple[CoverageRow, ...]
    render_plan: Mapping[str, str]


def sync_pi_targets(
    paths: Any, active: dict[str, str], variants: dict[str, dict[str, str]]
) -> dict[str, bool]:
    """Write the stable theme, both mode variants and the pair selection."""
    stable = pi_theme_content(active, name="dreamcoder")
    changed = {
        "pi_theme": write_if_changed(paths.pi_theme, stable, replace_symlink=True),
        "pi_theme_dark": write_if_changed(
            paths.pi_theme.parent / "dreamcoder-dark.json",
            pi_theme_content(variants["dark"]),
            replace_symlink=True,
        ),
        "pi_theme_light": write_if_changed(
            paths.pi_theme.parent / "dreamcoder-light.json",
            pi_theme_content(variants["light"]),
            replace_symlink=True,
        ),
        "pi_settings": ensure_pi_theme_settings(paths.pi_settings),
    }
    if paths.gentle_shell_theme is not None:
        gentle = paths.gentle_shell_theme
        changed["gentle_shell_theme"] = write_if_changed(gentle, stable, replace_symlink=True)
        changed["gentle_shell_theme_dark"] = write_if_changed(
            gentle.parent / "dreamcoder-dark.json",
            pi_theme_content(variants["dark"]),
            replace_symlink=True,
        )
        changed["gentle_shell_theme_light"] = write_if_changed(
            gentle.parent / "dreamcoder-light.json",
            pi_theme_content(variants["light"]),
            replace_symlink=True,
        )
    if paths.gentle_shell_settings is not None:
        changed["gentle_shell_settings"] = ensure_pi_theme_settings(paths.gentle_shell_settings)
    claude_theme = getattr(paths, "claude_theme", None)
    if claude_theme is not None:
        # One live slug (custom:dreamcoder) that follows the active mode.
        changed["claude_theme"] = write_if_changed(
            claude_theme, claude_code_theme_content(active), replace_symlink=True
        )
    return changed


def sync_ml4w_quickshell_opacity(target: Path | None, active: dict[str, str]) -> bool:
    """Write ML4W's shared Quickshell fill opacity from the panel token.

    Only where ~/.config/ml4w/settings exists. Every Quickshell surface watches
    the file, so the change applies without a reload.
    """
    if target is None or not target.parent.is_dir():
        return False
    return write_if_changed(target, ml4w_quickshell_opacity_content(active), replace_symlink=True)


def sync_ml4w_color_roles(target: Path | None, active: dict[str, str]) -> bool:
    """Write ML4W's single-colour files (primary, secondary, ...) from the palette.

    The app switcher (ALT+Tab) reads its accent from `primary`. Only where
    ~/.config/ml4w/colors exists; matugen's templates for these files are
    disabled by apply-ml4w-hooks.sh.
    """
    if target is None or not target.is_dir():
        return False
    changed = [
        write_if_changed(target / name, content, replace_symlink=True)
        for name, content in ml4w_color_roles_content(active).items()
    ]
    return any(changed)


def sync_btop_live_theme(target: Path | None, active: dict[str, str]) -> bool:
    """Write btop's live dreamcoder.theme with the active mode.

    Replaces a legacy symlink to per-mode copies in ~/.config/btop/themes
    instead of writing through it: those copies were never regenerated.
    Only where ~/.config/btop/themes exists.
    """
    if target is None or not target.parent.is_dir():
        return False
    return write_if_changed(target, btop_content(active), replace_symlink=True)


def sync_hyprtoolkit(target: Path | None, active: dict[str, str]) -> bool:
    """Write Hyprland's dialog colours (hyprtoolkit.conf) from the active palette.

    Only where ~/.config/hypr exists; its matugen template is disabled by
    apply-ml4w-hooks.sh.
    """
    if target is None or not target.parent.is_dir():
        return False
    return write_if_changed(target, hyprtoolkit_content(active), replace_symlink=True)


ZEN_IMPORT = '@import "dreamcoder.css";'
ZEN_STYLESHEETS_PREF = 'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);'
BACKUP_SUFFIX = ".dreamcoder-backup"


def _backup_once(path: Path) -> None:
    """Keep the user's original file the first time Dreamcoder changes it."""
    backup = path.with_name(path.name + BACKUP_SUFFIX)
    if path.is_file() and not backup.exists():
        backup.write_bytes(path.read_bytes())


def sync_zen_theme(profiles: tuple[Path, ...], dark: dict[str, str], light: dict[str, str]) -> bool:
    """Install the Dreamcoder Zen theme in each profile.

    Writes chrome/dreamcoder.css (both modes via light-dark()), makes
    userChrome.css import it first, and enables userChrome loading in user.js.
    Existing userChrome.css and user.js are backed up once before the first
    change; their content is otherwise preserved.
    """
    changed = False
    content = zen_dreamcoder_content(dark, light)
    for profile in profiles:
        chrome = profile / "chrome"
        chrome.mkdir(exist_ok=True)
        changed |= write_if_changed(chrome / "dreamcoder.css", content)
        user_chrome = chrome / "userChrome.css"
        current = user_chrome.read_text() if user_chrome.is_file() else ""
        if ZEN_IMPORT not in current.splitlines():
            _backup_once(user_chrome)
            user_chrome.write_text(ZEN_IMPORT + "\n" + current)
            changed = True
        user_js = profile / "user.js"
        prefs = user_js.read_text() if user_js.is_file() else ""
        if ZEN_STYLESHEETS_PREF not in prefs.splitlines():
            _backup_once(user_js)
            separator = "" if not prefs or prefs.endswith("\n") else "\n"
            user_js.write_text(prefs + separator + ZEN_STYLESHEETS_PREF + "\n")
            changed = True
    return changed


def sync_obsidian_snippet(
    vaults: tuple[Path, ...], dark: dict[str, str], light: dict[str, str]
) -> bool:
    """Install and enable the Dreamcoder snippet in each Obsidian vault.

    The snippet carries .theme-dark and .theme-light, and the vault's base
    theme is set to "system" so Obsidian follows the Dreamcoder mode. The
    original appearance.json is backed up once before the first change.
    """
    changed = False
    content = obsidian_snippet_content(dark, light)
    for vault in vaults:
        config = vault / ".obsidian"
        (config / "snippets").mkdir(exist_ok=True)
        changed |= write_if_changed(config / "snippets/dreamcoder.css", content)
        appearance = config / "appearance.json"
        data = json.loads(appearance.read_text()) if appearance.is_file() else {}
        snippets = list(data.get("enabledCssSnippets", []))
        if "dreamcoder" in snippets and data.get("theme") == "system":
            continue
        _backup_once(appearance)
        if "dreamcoder" not in snippets:
            snippets.append("dreamcoder")
        data["enabledCssSnippets"] = snippets
        data["theme"] = "system"
        appearance.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        changed = True
    return changed


def sync_hypr_dreamcoder_colors(target: Path | None, active: dict[str, str]) -> bool:
    """Write the Hyprland colours custom.lua loads last with the active mode.

    Replaces a legacy symlink to per-mode copies instead of writing through it:
    those copies were never regenerated, so Light loaded a retired palette.
    Only where ~/.config/hypr exists.
    """
    if target is None or not target.parent.is_dir():
        return False
    return write_if_changed(target, hypr_colors_lua_content(active), replace_symlink=True)


def sync_quickshell_overview_colors(target: Path | None, active: dict[str, str]) -> bool:
    """Write quickshell-overview's palette (SUPER+Tab) with the active Dreamcoder roles.

    Only where the overview is installed; its matugen template is disabled by
    apply-ml4w-hooks.sh.
    """
    if target is None or not target.parent.is_dir():
        return False
    return write_if_changed(
        target, quickshell_overview_colors_content(active), replace_symlink=True
    )


def sync_ml4w_colors(targets: tuple[Path, ...], active: dict[str, str]) -> dict[str, bool]:
    """Write ML4W's Quickshell colors.json copies with the active Dreamcoder palette.

    Only where the owning app directory already exists: creating it would make
    ML4W (or a machine without it) look installed. Matugen's own templates for
    these files are disabled by apply-ml4w-hooks.sh so wallpaper colours never
    overwrite them.
    """
    content = ml4w_colors_json_content(active)
    return {
        str(target): write_if_changed(target, content, replace_symlink=True)
        for target in targets
        if target.parent.is_dir()
    }


# Zellij loads named themes from ``<config dir>/themes/*.kdl``; config.kdl
# selects this stable name and the generated file carries the active mode.
ZELLIJ_THEME_NAME = "dreamcoder"


def zellij_active_theme_path(config_dir: Path) -> Path:
    return config_dir / "themes" / f"{ZELLIJ_THEME_NAME}.kdl"


def write_live_zellij_theme(zellij_config: Path, active: dict[str, str]) -> bool:
    """Write the live active Zellij theme only where Zellij is installed.

    Like ``update_zellij_config``, this is a no-op without a config file: a
    themes/ dir created into an empty ~/.config/zellij would make a later
    stow of DreamcoderZellij fail on an existing target.
    """
    if not zellij_config.exists():
        return False
    return write_if_changed(
        zellij_active_theme_path(zellij_config.parent),
        zellij_content(active, ZELLIJ_THEME_NAME),
    )


def sync_active_targets(
    paths: Any,
    active: dict[str, str],
    mode: str,
    variants: dict[str, dict[str, str]],
) -> dict[str, bool]:
    preflight_toolkit_paths(paths)
    return {
        "kitty": write_if_changed(paths.kitty, kitty_content(active)),
        "kitty_ui": write_if_changed(paths.kitty_ui, kitty_ui_content(active)),
        "kitty_config": ensure_kitty_ui_include(paths.kitty_config),
        "ghostty": write_if_changed(paths.ghostty, ghostty_content(active)),
        "ghostty_config": update_ghostty_theme(paths.ghostty_config, mode),
        # apply-theme-mode.sh links the live theme to a mode variant; replace
        # the link so the active palette never lands in the other variant.
        "warp": write_if_changed(paths.warp, warp_content(active), replace_symlink=True),
        "warp_settings": update_warp_settings(paths.warp_settings, mode),
        "opencode": write_if_changed(
            paths.opencode, opencode_content(active, transparent_background=True)
        ),
        "opencode_tui": write_opencode_tui(paths.opencode_tui),
        "opencode_agent_colors": update_opencode_agent_colors(
            paths.opencode_tui.parent / "opencode.json", active, variants
        ),
        "opencode_cleanup": cleanup_opencode_themes(paths.opencode),
        "codex_theme": write_if_changed(paths.codex_theme, codex_tmtheme_content(active)),
        "bat_theme": write_if_changed(
            paths.bat_theme_dir / "Dreamcoder.tmTheme", codex_tmtheme_content(active)
        ),
        "codex_config": ensure_codex_theme_config(paths.codex_config),
        **sync_pi_targets(paths, active, variants),
        **sync_toolkit_targets(paths, active, mode),
        "starship": write_if_changed(paths.starship, starship_content(active)),
        "tmux": write_if_changed(paths.tmux, tmux_content(active)),
        "lazygit": write_if_changed(paths.lazygit, lazygit_content(active)),
        "zellij": update_zellij_config(paths.zellij_config, mode),
        "zellij_theme": write_live_zellij_theme(paths.zellij_config, active),
        # New targets
        "nvim": write_if_changed(paths.nvim, nvim_dispatcher_content()),
        "zsh_syntax": write_if_changed(paths.zsh_syntax, zsh_syntax_content(active)),
        "ls_colors": write_if_changed(paths.ls_colors, ls_colors_content(active)),
        "bat": write_if_changed(paths.bat, bat_content(active)),
        "delta": write_if_changed(paths.delta, delta_content(active)),
        "fzf": write_if_changed(paths.fzf, fzf_content(active)),
        "btop": write_if_changed(paths.btop, btop_content(active)),
        "dunst": write_if_changed(paths.dunst, dunst_content(active)),
        "firefox": write_if_changed(paths.firefox, firefox_content(active)),
        "obsidian": write_if_changed(paths.obsidian, obsidian_content(active)),
        "cava": write_if_changed(paths.cava, cava_content(active)),
        # Desktop/WM targets
        "hyprland": write_if_changed(paths.hyprland, hypr_content(active)),
        "hypr_colors_lua": write_if_changed(paths.hypr_colors_lua, hypr_colors_lua_content(active)),
        "hypr_colors_conf": write_if_changed(
            paths.hypr_colors_conf, hypr_colors_conf_content(active)
        ),
        "waybar": write_if_changed(paths.waybar, waybar_content(active)),
        "waybar_matugen": write_if_changed(paths.waybar_matugen, waybar_matugen_content(active)),
        "rofi": write_if_changed(paths.rofi, rofi_content(active)),
        "rofi_matugen": write_if_changed(paths.rofi_matugen, rofi_matugen_content(active)),
        "ml4w_colors": any(sync_ml4w_colors(paths.ml4w_colors or (), active).values()),
        "ml4w_quickshell_opacity": sync_ml4w_quickshell_opacity(
            paths.ml4w_quickshell_opacity, active
        ),
        "ml4w_color_roles": sync_ml4w_color_roles(paths.ml4w_color_roles, active),
        "btop_live_theme": sync_btop_live_theme(paths.btop_live_theme, active),
        "hyprtoolkit": sync_hyprtoolkit(paths.hyprtoolkit, active),
        "zen_theme": sync_zen_theme(paths.zen_profiles or (), variants["dark"], variants["light"]),
        "obsidian_snippet": sync_obsidian_snippet(
            paths.obsidian_vaults or (), variants["dark"], variants["light"]
        ),
        "hypr_dreamcoder_colors": sync_hypr_dreamcoder_colors(paths.hypr_dreamcoder_colors, active),
        "quickshell_overview_colors": sync_quickshell_overview_colors(
            paths.quickshell_overview_colors, active
        ),
    }


# ------------------------------------------------------------------
# Declarative variant registry — each entry produces write_variant_files
# (+ active-file write when active_path is set). Uniform entries only;
# hyprland, waybar, rofi, nvim, and opencode-transparent
# stay as explicit calls below the loop.
# ------------------------------------------------------------------
D = {"dark": "dark", "light": "light"}

# ------------------------------------------------------------------
# Original design §5 matrix plus three optional toolkit ownership consumers.
# ------------------------------------------------------------------
# ``artifact`` is the deterministic Dark output path (relative to ROOT, POSIX
# separators) for repo-generation rows; the Light sibling follows the same
# naming with ``light``/``Light``. Active-only matugen bridges carry an
# ``active:<path>`` marker because their delivery is the live
# ``colors.css``/``colors.rasi`` file, not a repository artifact. ``source``
# records which sync branch owns the row (registry loop, explicit
# sync_repo_snippets() branch, or Herdr) and is the bijection-test hook.


class CoverageRow(NamedTuple):
    """One row of the coverage contract, including conditional consumers."""

    consumer_id: str
    klass: str
    writer: str
    artifact: str
    selection_strategy: str
    source: str


COVERAGE: tuple[CoverageRow, ...] = (
    CoverageRow(
        "kitty",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; kitty_content",
        "DreamcoderKitty/.config/kitty/colors-dreamcoder-dark.conf",
        "active symlink/file selects or receives the mode",
        "registry",
    ),
    CoverageRow(
        "kitty_ui",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; kitty_ui_content",
        "DreamcoderKitty/.config/kitty/dreamcoder-ui-dark.conf",
        "stable dreamcoder-ui.conf includes/contains the mode",
        "registry",
    ),
    CoverageRow(
        "ghostty",
        "variant file + active-selected",
        "write_variant_files + update_ghostty_theme; ghostty_content",
        "DreamcoderGhostty/.config/ghostty/themes/dreamcoder-dark",
        "keep the stable theme = dreamcoder selector",
        "registry",
    ),
    CoverageRow(
        "warp",
        "variant file + active-selected",
        "write_variant_files + update_warp_settings; warp_content",
        "DreamcoderWarp/.local/share/warp-terminal/themes/Dreamcoder-Dark.yaml",
        "active symlink/file selects it; mode-aware opacity/blur",
        "registry",
    ),
    CoverageRow(
        "starship",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; starship_content",
        "DreamcoderShell/.config/starship-dark.toml",
        "palette section [palettes.dreamcoder]",
        "registry",
    ),
    CoverageRow(
        "codex_app",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; opencode_content",
        "DreamcoderCodexApp/Dreamcoder-Dark.codex-theme.json",
        "stable Dreamcoder.codex-theme.json receives the active mode",
        "registry",
    ),
    CoverageRow(
        "codex_theme",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; codex_tmtheme_content",
        "DreamcoderCodexCLI/Dreamcoder-Dark.tmTheme",
        "stable Dreamcoder.tmTheme receives the active mode",
        "registry",
    ),
    CoverageRow(
        "bat_theme",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; codex_tmtheme_content",
        "DreamcoderBat/.config/bat/themes/Dreamcoder-Dark.tmTheme",
        "stable Dreamcoder.tmTheme receives the active mode",
        "registry",
    ),
    CoverageRow(
        "pi_theme",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; pi_theme_content",
        "DreamcoderPi/.pi/agent/themes/dreamcoder-dark.json",
        "stable dreamcoder.json receives/selects the active mode",
        "registry",
    ),
    CoverageRow(
        "antigravity",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; antigravity_content",
        "DreamcoderAntigravity/Dreamcoder-Dark.json",
        "stable Dreamcoder.json pinned to Dark; classified by details",
        "registry",
    ),
    CoverageRow(
        "tmux",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; tmux_content",
        "DreamcoderThemes/dreamcoder/tmux-dreamcoder-dark.conf",
        "active file receives the mode",
        "registry",
    ),
    CoverageRow(
        "lazygit",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; lazygit_content",
        "DreamcoderLazygit/.config/lazygit/config.dark.yml",
        "live ~/.config/lazygit/config.yml symlink selects the mode",
        "registry",
    ),
    CoverageRow(
        "zsh_syntax",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; zsh_syntax_content",
        "DreamcoderThemes/dreamcoder/zsh-syntax-highlighting-dreamcoder-dark.zsh",
        "active sourced file receives/selects the mode",
        "registry",
    ),
    CoverageRow(
        "ls_colors",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; ls_colors_content",
        "DreamcoderThemes/dreamcoder/ls-colors-dreamcoder-dark.sh",
        "active sourced file receives/selects the mode",
        "registry",
    ),
    CoverageRow(
        "bat",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; bat_content",
        "DreamcoderThemes/dreamcoder/bat-dreamcoder-dark.sh",
        "selects the mode TextMate sibling (BAT_THEME=Dreamcoder-Dark)",
        "registry",
    ),
    CoverageRow(
        "delta",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; delta_content",
        "DreamcoderThemes/dreamcoder/delta-dreamcoder-dark.gitconfig",
        "active include/symlink selects the mode; syntax-theme=Dreamcoder-Dark",
        "registry",
    ),
    CoverageRow(
        "fzf",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; fzf_content",
        "DreamcoderThemes/dreamcoder/fzf-dreamcoder-dark.sh",
        "active sourced file receives/selects the mode",
        "registry",
    ),
    CoverageRow(
        "btop",
        "variant file + active-selected",
        "write_variant_files + write_if_changed; btop_content",
        "DreamcoderThemes/dreamcoder/btop-dreamcoder-dark.theme",
        "active dreamcoder.theme symlink selects the mode",
        "registry",
    ),
    CoverageRow(
        "dunst",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; dunst_content",
        "DreamcoderThemes/dreamcoder/dunst-dreamcoder-dark.conf",
        "active included file receives/selects the mode",
        "registry",
    ),
    CoverageRow(
        "firefox",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; firefox_content",
        "DreamcoderThemes/dreamcoder/firefox-dreamcoder-dark.css",
        "active userChrome import receives/selects the mode",
        "registry",
    ),
    CoverageRow(
        "obsidian",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; obsidian_content",
        "DreamcoderThemes/dreamcoder/obsidian-dreamcoder-dark.css",
        "active snippet receives/selects the mode",
        "registry",
    ),
    CoverageRow(
        "cava",
        "snippet + active-selected",
        "write_variant_files + write_if_changed; cava_content",
        "DreamcoderThemes/dreamcoder/cava-dreamcoder-dark.config",
        "active include receives/selects the mode",
        "registry",
    ),
    CoverageRow(
        "opencode",
        "active-selected",
        "write_if_changed; opencode_content(transparent_background=True)",
        ".opencode/themes/dreamcoder.json",
        "stable theme ID dreamcoder overwritten with the active mode",
        "explicit",
    ),
    CoverageRow(
        "zellij",
        "variant file + active-selected",
        "write_if_changed; zellij_content + update_zellij_config",
        "DreamcoderZellij/.config/zellij/dreamcoder-dark.kdl",
        'generate KDL variants plus active themes/dreamcoder.kdl; select stable theme "dreamcoder"',
        "explicit",
    ),
    CoverageRow(
        "nvim",
        "variant file + active-selected",
        "write_variant_files + nvim_dispatcher_content; nvim_content",
        "DreamcoderNvim/.config/nvim/colors/dreamcoder-dark.lua",
        "dispatcher resolves DREAMCODER_THEME_MODE",
        "explicit",
    ),
    CoverageRow(
        "hyprland",
        "variant file + active-selected",
        "write_if_changed; hypr_content",
        "DreamcoderThemes/dreamcoder/hyprland-dark.conf",
        "stable hyprland.conf receives the mode; shell selector may point to a sibling",
        "explicit",
    ),
    CoverageRow(
        "hypr_colors_lua",
        "snippet + active-selected",
        "write_variant_files; hypr_colors_lua_content",
        "DreamcoderThemes/dreamcoder/hypr-colors-dark.lua",
        "active symlink/file selects the mode",
        "explicit",
    ),
    CoverageRow(
        "hypr_colors_conf",
        "snippet + active-selected",
        "write_variant_files; hypr_colors_conf_content",
        "DreamcoderThemes/dreamcoder/hypr-colors-dark.conf",
        "active symlink/file selects the mode",
        "explicit",
    ),
    CoverageRow(
        "waybar",
        "variant file + active-selected",
        "write_if_changed; waybar_content",
        "DreamcoderThemes/dreamcoder/waybar-dark.css",
        "stable/selected Waybar CSS receives the mode",
        "explicit",
    ),
    CoverageRow(
        "waybar_matugen",
        "snippet + active-selected",
        "write_if_changed; waybar_matugen_content",
        "active:waybar/colors.css",
        "write the mode directly; symlink-aware colors-{mode}.css selection",
        "explicit",
    ),
    CoverageRow(
        "rofi",
        "variant file + active-selected",
        "write_if_changed; rofi_content",
        "DreamcoderThemes/dreamcoder/rofi-dark.rasi",
        "stable/selected Rofi theme receives the mode",
        "explicit",
    ),
    CoverageRow(
        "rofi_matugen",
        "snippet + active-selected",
        "write_if_changed; rofi_matugen_content",
        "active:rofi/colors.rasi",
        "write the mode directly; symlink-aware colors-{mode}.rasi selection",
        "explicit",
    ),
    CoverageRow(
        "herdr",
        "variant file",
        "sync_herdr_repo_variants + write_if_changed; herdr_content",
        "DreamcoderHerdr/.config/herdr/dreamcoder/<version>/config.dark.toml",
        "config.{dark,light}.toml for every complete SUPPORTED_PROFILES entry; repository-only",
        "herdr",
    ),
)


COVERAGE += tuple(
    CoverageRow(
        target,
        "optional Dark overlay / Light release",
        "write_if_changed + reversible ownership writer",
        f"active:{target}_canonical",
        "managed selection; Light restores baseline",
        "toolkit",
    )
    for target in TOOLKIT_TARGETS
)


def validate_coverage_declaration(rows: tuple[CoverageRow, ...] = COVERAGE) -> list[str]:
    """Fail closed on missing, duplicate, or undeclared consumer coverage.

    Internal consistency gate (R5): the registry loop and the explicit
    branches must each be represented by exactly one row, with no duplicate
    consumer IDs. The external bijection with the sync branches lives in
    the coverage test; this helper proves the declaration itself is well
    formed.
    """
    problems: list[str] = []
    ids = [row.consumer_id for row in rows]
    duplicates = sorted({cid for cid in ids if ids.count(cid) > 1})
    if duplicates:
        problems.append(f"duplicate coverage consumer ids: {duplicates}")
    from .renderer_registry import EXPECTED_CONSUMER_IDS

    if set(ids) != EXPECTED_CONSUMER_IDS:
        problems.append("coverage consumer ids must equal renderer registry ids")
    toolkit_ids = {row.consumer_id for row in rows if row.source == "toolkit"}
    if toolkit_ids != set(TOOLKIT_TARGETS):
        problems.append("toolkit coverage must declare every conditional ownership branch")

    registry_dark = {
        (base / names["dark"]).relative_to(ROOT).as_posix()
        for base, names, _builder, _active in VARIANT_REGISTRY
    }
    declared_registry = {row.artifact for row in rows if row.source == "registry"}
    missing = sorted(registry_dark - declared_registry)
    extra = sorted(declared_registry - registry_dark)
    if missing or extra:
        problems.append(f"registry coverage mismatch: undeclared={missing}, unregistered={extra}")

    declared_explicit = [row.consumer_id for row in rows if row.source == "explicit"]
    if len(declared_explicit) != 10:
        problems.append(f"explicit branch coverage has {len(declared_explicit)} rows, expected 10")
    herdr_rows = [row for row in rows if row.source == "herdr"]
    if len(herdr_rows) != 1:
        problems.append(f"herdr coverage has {len(herdr_rows)} rows, expected 1")
    return problems


VARIANT_REGISTRY: list[tuple[Path, dict[str, str], Callable[..., str], Path | None]] = [
    # -- Terminal targets --
    (
        ROOT / "DreamcoderKitty/.config/kitty",
        {k: f"colors-dreamcoder-{v}.conf" for k, v in D.items()},
        kitty_content,
        None,
    ),
    (
        ROOT / "DreamcoderKitty/.config/kitty",
        {k: f"dreamcoder-ui-{v}.conf" for k, v in D.items()},
        kitty_ui_content,
        None,
    ),
    (
        ROOT / "DreamcoderGhostty/.config/ghostty/themes",
        {k: f"dreamcoder-{v}" for k, v in D.items()},
        ghostty_content,
        None,
    ),
    (
        ROOT / "DreamcoderWarp/.local/share/warp-terminal/themes",
        {k: f"Dreamcoder-{v.title()}.yaml" for k, v in D.items()},
        warp_content,
        None,
    ),
    # -- Shell / prompt --
    (
        ROOT / "DreamcoderShell/.config",
        {k: f"starship-{v}.toml" for k, v in D.items()},
        starship_content,
        None,
    ),
    # -- TUI / editor themes --
    (
        ROOT / "DreamcoderCodexApp",
        {k: f"Dreamcoder-{v.title()}.codex-theme.json" for k, v in D.items()},
        opencode_content,
        ROOT / "DreamcoderCodexApp/Dreamcoder.codex-theme.json",
    ),
    (
        ROOT / "DreamcoderCodexCLI",
        {k: f"Dreamcoder-{v.title()}.tmTheme" for k, v in D.items()},
        codex_tmtheme_content,
        ROOT / "DreamcoderCodexCLI/Dreamcoder.tmTheme",
    ),
    (
        ROOT / "DreamcoderBat/.config/bat/themes",
        {k: f"Dreamcoder-{v.title()}.tmTheme" for k, v in D.items()},
        codex_tmtheme_content,
        ROOT / "DreamcoderBat/.config/bat/themes/Dreamcoder.tmTheme",
    ),
    # -- Pi CLI --
    # active_path is None here: the unsuffixed dreamcoder.json keeps the
    # stable identity name "dreamcoder" so pi's own selection keeps resolving,
    # while the -dark/-light siblings carry their mode-suffixed names. The
    # stable file is written explicitly below with that name.
    (
        ROOT / "DreamcoderPi/.pi/agent/themes",
        {k: f"dreamcoder-{v}.json" for k, v in D.items()},
        pi_theme_content,
        None,
    ),
    # -- Antigravity --
    # active_path is None here: the unsuffixed Dreamcoder.json is pinned to
    # the Dark button palette (see the "Non-uniform entries" section below),
    # not the live active mode like other consumers' active files.
    (
        ROOT / "DreamcoderAntigravity",
        {k: f"Dreamcoder-{v.title()}.json" for k, v in D.items()},
        antigravity_content,
        None,
    ),
    # -- theme_dir entries (DreamcoderThemes/dreamcoder) --
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"zsh-syntax-highlighting-dreamcoder-{v}.zsh" for k, v in D.items()},
        zsh_syntax_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"ls-colors-dreamcoder-{v}.sh" for k, v in D.items()},
        ls_colors_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"bat-dreamcoder-{v}.sh" for k, v in D.items()},
        bat_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"delta-dreamcoder-{v}.gitconfig" for k, v in D.items()},
        delta_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"fzf-dreamcoder-{v}.sh" for k, v in D.items()},
        fzf_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"btop-dreamcoder-{v}.theme" for k, v in D.items()},
        btop_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"dunst-dreamcoder-{v}.conf" for k, v in D.items()},
        dunst_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"firefox-dreamcoder-{v}.css" for k, v in D.items()},
        firefox_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"obsidian-dreamcoder-{v}.css" for k, v in D.items()},
        obsidian_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"cava-dreamcoder-{v}.config" for k, v in D.items()},
        cava_content,
        None,
    ),
    (
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"tmux-dreamcoder-{v}.conf" for k, v in D.items()},
        tmux_content,
        None,
    ),
    (
        ROOT / "DreamcoderLazygit/.config/lazygit",
        {k: f"config.{v}.yml" for k, v in D.items()},
        lazygit_content,
        None,
    ),
]


def sync_herdr_repo_variants(
    variants: dict[str, dict[str, str]],
    profiles: tuple[HerdrProfile, ...] = SUPPORTED_PROFILES,
) -> list[bool]:
    """Generate managed repository variants for every supported profile.

    Repository variants only; never select or touch a live configuration.
    """
    changes: list[bool] = []
    for profile in profiles:
        if profile is None or not profile.is_complete:
            continue
        base = ROOT / "DreamcoderHerdr/.config/herdr/dreamcoder" / profile.evidence.version
        changes.append(
            write_if_changed(
                base / "config.dark.toml", herdr_content(profile, "dark", variants["dark"])
            )
        )
        changes.append(
            write_if_changed(
                base / "config.light.toml", herdr_content(profile, "light", variants["light"])
            )
        )
    return changes


def write_active_repo_file(path: Path, content: str) -> bool:
    """write_if_changed for a generated repository "active" mirror.

    Active mirrors are gitignored and untracked: the repo pass regenerates
    them for the current mode (``DREAMCODER_WRITE_LIVE=0`` runs only this
    pass), so a fresh clone gets them before stow links them and a Light/Dark
    flip never changes a tracked file.

    Unlike a live ~/.config target, this path must always be an
    independent file: an external mode selector, prior manual edit, or a
    stale artifact from an older sync can leave it as a symlink to one of
    its own -dark/-light siblings, and write_if_changed follows
    symlinks — so writing the current active mode's content here would
    silently overwrite whichever sibling the symlink happened to point
    to (exactly the DreamcoderKitty/dreamcoder-ui.conf corruption fixed
    earlier). Unlink first so every active_path write in this module goes
    through the same guard instead of being patched one consumer at a
    time as each is discovered.
    """
    if path.is_symlink():
        path.unlink()
    return write_if_changed(path, content)


def sync_repo_snippets(variants: dict[str, dict[str, str]], active: dict[str, str]) -> list[bool]:
    repo_changes: list[bool] = []

    # ---- Declarative registry loop ----
    for base, names, builder, active_path in VARIANT_REGISTRY:
        repo_changes += write_variant_files(base, names, builder, variants)
        if active_path is not None:
            repo_changes.append(write_active_repo_file(active_path, builder(active)))

    # ---- Non-uniform entries (explicit calls) ----

    # Antigravity active file: button.background/foreground must always
    # resolve Dark's accent_2/on_accent (verify-theme-health.py
    # check_antigravity_files), independent of the currently active mode.
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderAntigravity/Dreamcoder.json",
            antigravity_content(variants["dark"]),
        )
    )

    # Kitty UI active file (variants handled by VARIANT_REGISTRY above).
    # This path can be left as a symlink to one of the -dark/-light
    # siblings by an external mode selector; write_if_changed would follow
    # that symlink and overwrite the sibling's own content instead of this
    # file's, so unlink it first to guarantee an independent write target.
    kitty_ui_active_path = ROOT / "DreamcoderKitty/.config/kitty/dreamcoder-ui.conf"
    if kitty_ui_active_path.is_symlink():
        kitty_ui_active_path.unlink()
    repo_changes.append(write_active_repo_file(kitty_ui_active_path, kitty_ui_content(active)))

    # Opencode dotfile (transparent_background=True)
    repo_changes.append(
        write_active_repo_file(
            ROOT / ".opencode/themes/dreamcoder.json",
            opencode_content(active, transparent_background=True),
        )
    )

    # Pi CLI active file: stable identity name, independent of the mode.
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderPi/.pi/agent/themes/dreamcoder.json",
            pi_theme_content(active, name="dreamcoder"),
        )
    )

    # Hyprland — per-mode + active
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/hyprland-dark.conf",
            hypr_content(variants["dark"]),
        )
    )
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/hyprland-light.conf",
            hypr_content(variants["light"]),
        )
    )
    repo_changes += write_variant_files(
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"hypr-colors-{v}.lua" for k, v in D.items()},
        hypr_colors_lua_content,
        variants,
    )
    repo_changes += write_variant_files(
        ROOT / "DreamcoderThemes/dreamcoder",
        {k: f"hypr-colors-{v}.conf" for k, v in D.items()},
        hypr_colors_conf_content,
        variants,
    )

    # Waybar — per-mode + active
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/waybar-dark.css",
            waybar_content(variants["dark"]),
        )
    )
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/waybar-light.css",
            waybar_content(variants["light"]),
        )
    )

    # Rofi — per-mode + active
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/rofi-dark.rasi",
            rofi_content(variants["dark"]),
        )
    )
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/rofi-light.rasi",
            rofi_content(variants["light"]),
        )
    )

    # Desktop/WM active files (no suffix — tracks current mode)
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/hyprland.conf", hypr_content(active)
        )
    )
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dreamcoder/waybar.css", waybar_content(active)
        )
    )
    repo_changes.append(
        write_active_repo_file(ROOT / "DreamcoderThemes/dreamcoder/rofi.rasi", rofi_content(active))
    )

    # Repo-root active files — the tracked copies users install to apps that
    # COPY the theme (firefox userChrome, obsidian, bat, delta, ...), as
    # opposed to the subdir actives above which symlinked desktop targets
    # consume. sync_active_targets writes the same paths from live config;
    # writing them here too keeps repo-only generation from leaving the two
    # active sets out of sync.
    repo_changes += [
        write_active_repo_file(
            ROOT / "DreamcoderThemes/zsh-syntax-highlighting-dreamcoder.zsh",
            zsh_syntax_content(active),
        ),
        write_active_repo_file(
            ROOT / "DreamcoderThemes/ls-colors-dreamcoder.sh", ls_colors_content(active)
        ),
        write_active_repo_file(ROOT / "DreamcoderThemes/bat-dreamcoder.sh", bat_content(active)),
        write_active_repo_file(
            ROOT / "DreamcoderThemes/delta-dreamcoder.gitconfig", delta_content(active)
        ),
        write_active_repo_file(ROOT / "DreamcoderThemes/fzf-dreamcoder.sh", fzf_content(active)),
        write_active_repo_file(
            ROOT / "DreamcoderThemes/btop-dreamcoder.theme", btop_content(active)
        ),
        write_active_repo_file(
            ROOT / "DreamcoderThemes/dunst-dreamcoder.conf", dunst_content(active)
        ),
        write_active_repo_file(
            ROOT / "DreamcoderThemes/firefox-dreamcoder.css", firefox_content(active)
        ),
        write_active_repo_file(
            ROOT / "DreamcoderThemes/obsidian-dreamcoder.css", obsidian_content(active)
        ),
        write_active_repo_file(
            ROOT / "DreamcoderThemes/cava-dreamcoder.config", cava_content(active)
        ),
        write_active_repo_file(ROOT / "DreamcoderThemes/hyprland.conf", hypr_content(active)),
        write_active_repo_file(ROOT / "DreamcoderThemes/waybar.css", waybar_content(active)),
        write_active_repo_file(ROOT / "DreamcoderThemes/rofi.rasi", rofi_content(active)),
        write_active_repo_file(
            ROOT / "DreamcoderLazygit/.config/lazygit/config.yml", lazygit_content(active)
        ),
    ]

    # Stow-routed active mirrors. Live installs reach these repo files through
    # stow symlinks, so they must exist before stow runs: the repo pass writes
    # them with the same renderer the live write uses, byte for byte.
    repo_changes += [
        write_active_repo_file(
            ROOT / "DreamcoderShell/.config/starship.toml", starship_content(active)
        ),
        write_active_repo_file(
            ROOT / "DreamcoderGhostty/.config/ghostty/themes/dreamcoder", ghostty_content(active)
        ),
        write_active_repo_file(
            ROOT / "DreamcoderTmux/.config/tmux/tmux-dreamcoder.conf", tmux_content(active)
        ),
        write_active_repo_file(
            ROOT / "DreamcoderWarp/.local/share/warp-terminal/themes/Dreamcoder.yaml",
            warp_content(active),
        ),
        # Formerly a tracked symlink re-pointed per mode; now an independent
        # generated file like dreamcoder-ui.conf (the bridge flips only act
        # on symlinks, so they leave it alone).
        write_active_repo_file(
            ROOT / "DreamcoderKitty/.config/kitty/colors-dreamcoder.conf", kitty_content(active)
        ),
    ]

    # Zellij — the mode variants plus the active ``themes/dreamcoder.kdl``
    # that the stable ``theme "dreamcoder"`` selector in config.kdl resolves
    # (design §5 row 13).
    repo_changes.append(
        write_active_repo_file(
            zellij_active_theme_path(ROOT / "DreamcoderZellij/.config/zellij"),
            zellij_content(active, ZELLIJ_THEME_NAME),
        )
    )
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderZellij/.config/zellij/dreamcoder-dark.kdl",
            zellij_content(variants["dark"], "dreamcoder-dark"),
        )
    )
    repo_changes.append(
        write_active_repo_file(
            ROOT / "DreamcoderZellij/.config/zellij/dreamcoder-light.kdl",
            zellij_content(variants["light"], "dreamcoder-light"),
        )
    )

    # Herdr repository variants are intentionally separate from live selection.
    repo_changes += sync_herdr_repo_variants(variants)
    for mode_name in ("dark", "light"):
        repo_changes.append(
            write_active_repo_file(
                ROOT / f"DreamcoderHerdr/.config/herdr-app/themes/dreamcoder-{mode_name}.json",
                herdr_app_theme_content(variants[mode_name]),
            )
        )
        repo_changes.append(
            write_active_repo_file(
                ROOT
                / f"DreamcoderHerdr/.config/herdr-app/themes/dreamcoder-shell-{mode_name}.json",
                gentle_shell_theme_content(variants[mode_name], mode_name),
            )
        )
        repo_changes.append(
            write_active_repo_file(
                ROOT / f"DreamcoderClaudeCode/.claude/themes/dreamcoder-{mode_name}.json",
                claude_code_theme_content(variants[mode_name]),
            )
        )
    # Vendored Gentle Shell Desktop mods: recolour their tokens.js tables.
    for tokens_js in sorted(
        (ROOT / "DreamcoderHerdr/.config/herdr-app/mods").glob("gentle-*/tokens.js")
    ):
        repo_changes.append(
            write_active_repo_file(
                tokens_js,
                gentle_tokens_js_content(
                    tokens_js.read_text(), variants["dark"], variants["light"]
                ),
            )
        )

    # README
    repo_changes.append(
        write_active_repo_file(ROOT / "DreamcoderThemes/dreamcoder/README.md", readme_content())
    )

    # Nvim variant files
    nvim_dir = ROOT / "DreamcoderNvim/.config/nvim/colors"
    repo_changes += write_variant_files(
        nvim_dir,
        {k: f"dreamcoder-{v}.lua" for k, v in D.items()},
        nvim_content,
        variants,
    )

    return repo_changes


def sync_bat_theme_variants(paths: Any, variants: dict[str, dict[str, str]]) -> list[bool]:
    mode_names = {"dark": "dark", "light": "light"}
    return write_variant_files(
        paths.bat_theme_dir,
        {k: f"Dreamcoder-{v.title()}.tmTheme" for k, v in mode_names.items()},
        codex_tmtheme_content,
        variants,
    )


def print_summary(
    mode: str, paths: Any, changed: dict[str, bool], repo_changes: list[bool]
) -> None:
    print(f"Synced Dreamcoder {mode} identity")
    print(f"Kitty: {paths.kitty}")
    print(f"Kitty UI: {paths.kitty_ui}")
    print(f"Ghostty: {paths.ghostty}")
    print(f"Herdr repository variants: {paths.herdr_repo_variants}")
    print(f"Warp: {paths.warp}")
    print(f"opencode: {paths.opencode}")
    print(f"opencode tui: {paths.opencode_tui}")
    print(f"Codex CLI theme: {paths.codex_theme}")
    print(f"Bat theme dir: {paths.bat_theme_dir}")
    print(f"PI CLI theme: {paths.pi_theme}")
    print(f"PI CLI settings: {paths.pi_settings}")
    print(f"Gentle Shell theme: {paths.gentle_shell_theme}")
    print(f"Gentle Shell settings: {paths.gentle_shell_settings}")
    print(f"Starship: {paths.starship}")
    print(f"Lazygit: {paths.lazygit}")
    # New targets
    print(f"Neovim: {paths.nvim}")
    print(f"Zsh-syntax-highlighting: {paths.zsh_syntax}")
    print(f"LS_COLORS: {paths.ls_colors}")
    print(f"Bat: {paths.bat}")
    print(f"Delta: {paths.delta}")
    print(f"Fzf: {paths.fzf}")
    print(f"Btop: {paths.btop}")
    print(f"Dunst: {paths.dunst}")
    print(f"Firefox: {paths.firefox}")
    print(f"Obsidian: {paths.obsidian}")
    print(f"Cava: {paths.cava}")
    # Desktop/WM targets
    print(f"Hyprland: {paths.hyprland}")
    print(f"Hyprland colors.lua: {paths.hypr_colors_lua}")
    print(f"Hyprland colors.conf: {paths.hypr_colors_conf}")
    print(f"Waybar: {paths.waybar}")
    print(f"Waybar matugen: {paths.waybar_matugen}")
    print(f"Rofi: {paths.rofi}")
    print(f"Rofi matugen: {paths.rofi_matugen}")
    print("Changed: " + " ".join(f"{key}={flag}" for key, flag in changed.items()))
    print(f"Repo variant/snippet changes: {sum(repo_changes)}")


def render_coverage_plan(
    paths: Any,
    active: dict[str, str],
    mode: str,
    variants: dict[str, dict[str, str]],
) -> dict[str, str]:
    """Render content for every one of the 36 coverage consumers in memory.

    Pure rendering: no writer, selector, or filesystem mutation (R5, ADR-004).
    This is the preparation boundary's in-memory 36-target render — the subject
    of the coverage assertion and the render-variant plan the activation
    transaction commits. Renderers still receive only ``dict[str, str]``.
    """
    plan: dict[str, str] = {
        "kitty": kitty_content(active),
        "kitty_ui": kitty_ui_content(active),
        "ghostty": ghostty_content(active),
        "warp": warp_content(active),
        "opencode": opencode_content(active, transparent_background=True),
        "codex_theme": codex_tmtheme_content(active),
        "bat_theme": codex_tmtheme_content(active),
        "pi_theme": pi_theme_content(active, name="dreamcoder"),
        "starship": starship_content(active),
        "tmux": tmux_content(active),
        "lazygit": lazygit_content(active),
        "nvim": nvim_dispatcher_content(),
        "zsh_syntax": zsh_syntax_content(active),
        "ls_colors": ls_colors_content(active),
        "bat": bat_content(active),
        "delta": delta_content(active),
        "fzf": fzf_content(active),
        "btop": btop_content(active),
        "dunst": dunst_content(active),
        "firefox": firefox_content(active),
        "obsidian": obsidian_content(active),
        "cava": cava_content(active),
        "hyprland": hypr_content(active),
        "hypr_colors_lua": hypr_colors_lua_content(active),
        "hypr_colors_conf": hypr_colors_conf_content(active),
        "waybar": waybar_content(active),
        "waybar_matugen": waybar_matugen_content(active),
        "rofi": rofi_content(active),
        "rofi_matugen": rofi_matugen_content(active),
        # Selector and repository-only consumers (design §5 rows 13/6/10/32),
        # rendered exactly as sync_repo_snippets() writes them: the Codex app
        # active file follows the active palette, Antigravity's active file is
        # pinned to Dark, and Herdr renders the base mode's variant.
        "zellij": zellij_content(active, ZELLIJ_THEME_NAME),
        "codex_app": opencode_content(active),
        "antigravity": antigravity_content(variants["dark"]),
    }
    plan["gentle_shell_theme"] = plan["pi_theme"]
    # Dark-only assets stay rendered and covered even when optional configs are absent.
    toolkit_palette = active if mode == "dark" else variants["dark"]
    plan.update(
        {
            "gtk3": gtk_content(toolkit_palette),
            "gtk4": gtk_content(toolkit_palette),
            "qt6ct": qt6ct_content(toolkit_palette),
        }
    )
    complete = next((p for p in SUPPORTED_PROFILES if p is not None and p.is_complete), None)
    plan["herdr"] = herdr_content(complete, mode, variants[mode]) if complete else ""
    return plan


def prepare(base: str) -> PreparedSync:
    """Validate-first preparation boundary (design §4, ADR-004; task 5.1).

    Loads canonical variants/guardrails, adapts the base palette, validates
    it with the independent WCAG 2.2 + APCA dual gate, renders all 36
    coverage consumers in memory, and asserts the coverage declaration —
    with ZERO filesystem writes. ``main()`` and the CLI activation
    transaction commit the returned immutable plan; a failed gate raises
    ``ThemeGateError`` before any writer, selector, or settings mutation
    (R4/R8).
    """
    if base not in {"light", "dark"}:
        raise SystemExit(f"base mode must be 'light' or 'dark' (got '{base}')")

    paths = theme_paths()
    try:
        preflight_toolkit_paths(paths)
    except ValueError as exc:
        raise ThemeGateError([str(exc)], kind="Toolkit preflight failed") from exc
    guardrails = load_guardrails(paths.tokens_file)
    variants = load_variants(DEFAULT_VARIANTS, paths.tokens_file)
    active = adaptive_palette(variants[base], base, paths.wallpaper, adaptive_enabled())

    gate_errors = validate_palette(active, guardrails, mode=base)
    if gate_errors:
        raise ThemeGateError(gate_errors)

    coverage_problems = validate_coverage_declaration(COVERAGE)
    if coverage_problems:
        raise ThemeGateError(coverage_problems, kind="Coverage gate failed")

    render_plan = render_coverage_plan(paths, active, base, variants)
    missing = [row.consumer_id for row in COVERAGE if row.consumer_id not in render_plan]
    if missing:
        raise ThemeGateError(
            [f"coverage consumer not rendered in preparation: {sorted(missing)}"],
            kind="Coverage gate failed",
        )

    return PreparedSync(
        mode=base,
        active=active,
        variants=variants,
        coverage=COVERAGE,
        render_plan=render_plan,
    )


def _parse_args(argv: Sequence[str] | None) -> None:
    """Reject anything unknown before a single side effect runs.

    sync takes no options: the mode and write behaviour come from the
    environment. Parsing first is what keeps ``--help`` from syncing.
    """
    parser = argparse.ArgumentParser(
        prog="dreamcoder sync",
        description="Regenerate the Dreamcoder theme from tokens.json and apply the active mode.",
        epilog=(
            "environment: DREAMCODER_THEME_MODE=light|dark selects the mode (default: the "
            "persisted live mode, then dark); DREAMCODER_WRITE_REPO=0 skips repository "
            "outputs and writes live targets only; DREAMCODER_WRITE_LIVE=0 runs a repo-only "
            "sync: it regenerates every repository variant and active mirror and touches "
            "nothing under $HOME (no live configs, bat cache, Orca, or reloads)."
        ),
    )
    parser.parse_args(argv)


def _repo_only_sync(prepared: PreparedSync) -> None:
    """``DREAMCODER_WRITE_LIVE=0``: regenerate repository outputs only.

    Used by CI and the installer before stow: every repository variant and
    active mirror is written, and nothing under ``$HOME`` is touched — no
    live configs, toolkit files, bat cache, Orca settings, or reloads.
    """
    repo_changes = sync_repo_snippets(prepared.variants, prepared.active)
    starship = ROOT / "DreamcoderShell/.config/starship.toml"
    # `starship explain` logs to ~/.cache/starship unless STARSHIP_CACHE says
    # otherwise; point it at a throwaway directory so $HOME stays untouched.
    previous_cache = os.environ.get("STARSHIP_CACHE")
    with tempfile.TemporaryDirectory(prefix="dreamcoder-starship-") as cache:
        os.environ["STARSHIP_CACHE"] = cache
        try:
            starship_ok = valid_starship(starship)
        finally:
            if previous_cache is None:
                os.environ.pop("STARSHIP_CACHE", None)
            else:
                os.environ["STARSHIP_CACHE"] = previous_cache
    if not starship_ok:
        raise SystemExit(f"Generated Starship config is invalid: {starship}")
    print(f"Synced Dreamcoder {prepared.mode} identity (repo-only)")
    print(f"Repo variant/snippet changes: {sum(repo_changes)}")


def main(argv: Sequence[str] | None = None) -> None:
    _parse_args(argv)
    if not write_live_enabled() and not write_repo_enabled():
        raise SystemExit(
            "DREAMCODER_WRITE_LIVE=0 and DREAMCODER_WRITE_REPO=0 leave nothing to write"
        )
    gen = ROOT / "scripts" / "generate-palette-tokens.py"
    if gen.is_file():
        subprocess.run([sys.executable, str(gen)], check=True)
    paths = theme_paths()
    base = theme_mode()

    # Validation-first preparation (R4, design §4): the final palette must pass
    # the independent WCAG 2.2 + APCA dual gate and the 36-consumer coverage
    # assertion BEFORE any writer or selector runs. A failed gate exits non-zero
    # with zero writes and no settings mutation.
    try:
        prepared = prepare(base)
    except ThemeGateError as exc:
        raise SystemExit(str(exc)) from None

    if not write_live_enabled():
        _repo_only_sync(prepared)
        return

    changed = sync_active_targets(paths, prepared.active, prepared.mode, prepared.variants)
    bat_variant_changes = sync_bat_theme_variants(paths, prepared.variants)
    repo_changes = (
        sync_repo_snippets(prepared.variants, prepared.active) if write_repo_enabled() else []
    )
    changed["bat_theme_variants"] = any(bat_variant_changes)

    # Repository mirrors can share the live Bat sources through symlinks.
    # Compile only after every source/variant write, even when nothing changed.
    try:
        ensure_bat_cache(paths)
    except BatCacheError as exc:
        raise SystemExit(str(exc)) from None

    if not valid_starship(paths.starship):
        raise SystemExit(f"Generated Starship config is invalid: {paths.starship}")
    print_summary(prepared.mode, paths, changed, repo_changes)

    # Best-effort, outside the coverage contract: Orca lives
    # entirely in the user's live settings file, so a failure here must
    # never abort the rest of sync.
    try:
        orca_status = sync_orca_theme(prepared.active, prepared.variants, prepared.mode)
    except OSError as exc:
        orca_status = f"skipped-error: {exc}"
    print(f"Orca terminal theme: {orca_status}")


if __name__ == "__main__":
    main()
