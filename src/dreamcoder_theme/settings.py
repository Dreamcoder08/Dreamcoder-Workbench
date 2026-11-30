"""Runtime configuration for Dreamcoder theme sync."""

from __future__ import annotations

import configparser
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PI_THEME_SCHEMA = (
    "https://raw.githubusercontent.com/earendil-works/pi/main/"
    "packages/coding-agent/src/modes/interactive/theme/theme-schema.json"
)


@dataclass(frozen=True)
class ThemePaths:
    kitty: Path
    kitty_config: Path
    kitty_ui: Path
    ghostty: Path
    ghostty_config: Path
    starship: Path
    tmux: Path
    lazygit: Path
    zellij_config: Path
    warp: Path
    warp_settings: Path
    opencode: Path
    opencode_tui: Path
    codex_theme: Path
    codex_config: Path
    pi_theme: Path
    pi_settings: Path
    wallpaper: Path
    tokens_file: Path
    # New targets
    bat_theme_dir: Path
    nvim: Path
    zsh_syntax: Path
    ls_colors: Path
    bat: Path
    delta: Path
    fzf: Path
    btop: Path
    dunst: Path
    firefox: Path
    obsidian: Path
    cava: Path
    # Desktop/WM targets
    hyprland: Path
    hypr_colors_lua: Path
    hypr_colors_conf: Path
    waybar: Path
    waybar_matugen: Path
    rofi: Path
    rofi_matugen: Path
    # Optional toolkits opt in through existing configs or explicit CONFIG overrides.
    gtk3_config: Path | None = None
    # Claude Code custom theme, rewritten with the active mode (live-reloaded).
    claude_theme: Path | None = None
    # ML4W Quickshell colour copies (status bar, sidebar, dock, power menu);
    # each is written only where its app directory exists.
    ml4w_colors: tuple[Path, ...] | None = None
    # ML4W's shared Quickshell fill opacity, driven by the panel token.
    ml4w_quickshell_opacity: Path | None = None
    # ML4W's single-colour files (primary, secondary, ...) read by the app switcher.
    ml4w_color_roles: Path | None = None
    # quickshell-overview's palette (SUPER+Tab overview).
    quickshell_overview_colors: Path | None = None
    # Hyprland colours that custom.lua loads last (overrides colors.lua).
    hypr_dreamcoder_colors: Path | None = None
    # Zen profiles (profiles.ini) and Obsidian vaults (obsidian.json) that get
    # the Dreamcoder theme; each file carries both modes.
    zen_profiles: tuple[Path, ...] | None = None
    obsidian_vaults: tuple[Path, ...] | None = None
    # btop's live theme (btop.conf selects color_theme = "dreamcoder").
    btop_live_theme: Path | None = None
    # Hyprland's own dialogs (hyprland-guiutils).
    hyprtoolkit: Path | None = None
    gtk3_canonical: Path | None = None
    gtk3_state: Path | None = None
    gtk4_config: Path | None = None
    gtk4_canonical: Path | None = None
    gtk4_state: Path | None = None
    qt6ct_config: Path | None = None
    qt6ct_canonical: Path | None = None
    qt6ct_state: Path | None = None
    # GTK/Qt Light overlay: its own canonical asset and ownership state, so the
    # Dark selection (and its existing state) is never rebound. None keeps the
    # legacy behaviour where Light only releases the Dark selection.
    gtk3_light_canonical: Path | None = None
    gtk3_light_state: Path | None = None
    gtk4_light_canonical: Path | None = None
    gtk4_light_state: Path | None = None
    qt6ct_light_canonical: Path | None = None
    qt6ct_light_state: Path | None = None
    gentle_shell_theme: Path | None = None
    gentle_shell_settings: Path | None = None
    herdr_repo_variants: Path = field(
        default_factory=lambda: ROOT / "DreamcoderHerdr/.config/herdr/dreamcoder"
    )
    herdr_managed_root: Path = field(
        default_factory=lambda: Path(tempfile.gettempdir()) / "dreamcoder-herdr-managed"
    )
    herdr_selector: Path = field(
        default_factory=lambda: Path(tempfile.gettempdir()) / "dreamcoder-herdr-selector.toml"
    )
    herdr_state: Path = field(
        default_factory=lambda: Path(tempfile.gettempdir()) / "dreamcoder-herdr-state.json"
    )
    herdr_lock: Path = field(
        default_factory=lambda: Path(tempfile.gettempdir()) / "dreamcoder-herdr-activate.lock"
    )


def persisted_theme_mode() -> str | None:
    """Return the base mode apply-theme-mode.sh persisted, or None.

    ``~/.cache/dreamcoder/cursor-cli.env`` is the live mode record every
    mode switch writes (Neovim reads the same file as its fallback).
    """
    cache_home = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    try:
        lines = (cache_home / "dreamcoder" / "cursor-cli.env").read_text().splitlines()
    except OSError:
        return None
    for line in lines:
        key, _, value = line.removeprefix("export ").partition("=")
        if key.strip() == "DREAMCODER_THEME_MODE":
            mode = value.strip().strip("\"'").lower()
            return mode if mode in {"dark", "light"} else None
    return None


def theme_mode() -> str:
    # Precedence: explicit env override, then the persisted live mode, then
    # Dreamcoder Dark as the repo default. Without the persisted fallback a
    # bare `dreamcoder sync` rendered Dark over a system running Light; a clean
    # env (CI, fresh shell) still never regenerates the legacy light palette.
    env_mode = os.environ.get("DREAMCODER_THEME_MODE")
    if env_mode is None:
        return persisted_theme_mode() or "dark"
    mode = env_mode.lower()
    if mode not in {"dark", "light"}:
        raise SystemExit("DREAMCODER_THEME_MODE must be 'dark' or 'light'")
    return mode


def _zen_profiles(zen_home: Path) -> tuple[Path, ...]:
    """Zen profile directories listed in profiles.ini that exist on disk."""
    override = os.environ.get("DREAMCODER_ZEN_PROFILES")
    if override is not None:
        return tuple(Path(part) for part in override.split(os.pathsep) if part)
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(zen_home / "profiles.ini", encoding="utf-8")
    except (OSError, configparser.Error):
        return ()
    profiles = []
    for section in parser.sections():
        raw = parser.get(section, "Path", fallback="").strip()
        if not section.startswith("Profile") or not raw:
            continue
        relative = parser.get(section, "IsRelative", fallback="1").strip() == "1"
        path = zen_home / raw if relative else Path(raw)
        if path.is_dir():
            profiles.append(path)
    return tuple(profiles)


def _obsidian_vaults(config: Path) -> tuple[Path, ...]:
    """Obsidian vaults listed in obsidian.json that exist on disk."""
    override = os.environ.get("DREAMCODER_OBSIDIAN_VAULTS")
    if override is not None:
        return tuple(Path(part) for part in override.split(os.pathsep) if part)
    try:
        vaults = json.loads(config.read_text()).get("vaults", {})
    except (OSError, ValueError, AttributeError):
        return ()
    paths = (Path(entry.get("path", "")) for entry in vaults.values() if isinstance(entry, dict))
    return tuple(path for path in paths if (path / ".obsidian").is_dir())


def _ml4w_colors_paths(config_home: Path, data_home: Path) -> tuple[Path, ...]:
    override = os.environ.get("DREAMCODER_ML4W_COLORS")
    if override:
        return tuple(Path(part) for part in override.split(os.pathsep) if part)
    return (
        config_home / "ml4w/colors/colors.json",
        data_home / "ml4w-dotfiles-settings/colors/colors.json",
        config_home / "ml4w-dock/colors.json",
        config_home / "ml4w-powermenu/colors.json",
    )


def theme_paths() -> ThemePaths:
    config_home = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    pi_agent_home = Path(
        os.environ.get(
            "PI_CODING_AGENT_DIR", os.environ.get("PI_AGENT_DIR", Path.home() / ".pi/agent")
        )
    ).expanduser()
    gentle_shell_home = Path(
        os.environ.get("GENTLE_SHELL_HOME", Path.home() / ".gentle-shell/agent")
    ).expanduser()
    dreamcoder_theme = ROOT / "DreamcoderThemes/dreamcoder"
    return ThemePaths(
        kitty=Path(os.environ.get("KITTY_COLORS", config_home / "kitty/colors-dreamcoder.conf")),
        kitty_config=Path(os.environ.get("KITTY_CONFIG", config_home / "kitty/kitty.conf")),
        kitty_ui=Path(
            os.environ.get("KITTY_DREAMCODER_UI", config_home / "kitty/dreamcoder-ui.conf")
        ),
        ghostty=Path(os.environ.get("GHOSTTY_THEME", config_home / "ghostty/themes/dreamcoder")),
        ghostty_config=Path(os.environ.get("GHOSTTY_CONFIG", config_home / "ghostty/config")),
        starship=Path(os.environ.get("STARSHIP_CONFIG", config_home / "starship.toml")),
        tmux=Path(os.environ.get("TMUX_THEME", config_home / "tmux/tmux-dreamcoder.conf")),
        lazygit=Path(
            os.environ.get(
                "DREAMCODER_LAZYGIT_THEME",
                ROOT / "DreamcoderLazygit/.config/lazygit/config.yml",
            )
        ),
        zellij_config=Path(os.environ.get("ZELLIJ_CONFIG", config_home / "zellij/config.kdl")),
        herdr_repo_variants=ROOT / "DreamcoderHerdr/.config/herdr/dreamcoder",
        herdr_managed_root=config_home / "herdr/dreamcoder/0.7.3",
        herdr_selector=config_home / "herdr/config.toml",
        herdr_state=config_home / "herdr/dreamcoder/state.json",
        herdr_lock=config_home / "herdr/dreamcoder/activate.lock",
        warp=Path(os.environ.get("WARP_THEME", data_home / "warp-terminal/themes/Dreamcoder.yaml")),
        warp_settings=Path(
            os.environ.get("WARP_SETTINGS", data_home / "warp-terminal/settings.toml")
        ),
        opencode=Path(
            os.environ.get("OPENCODE_THEME", config_home / "opencode/themes/dreamcoder.json")
        ),
        opencode_tui=Path(os.environ.get("OPENCODE_TUI", config_home / "opencode/tui.json")),
        codex_theme=Path(os.environ.get("CODEX_THEME", codex_home / "themes/Dreamcoder.tmTheme")),
        codex_config=Path(os.environ.get("CODEX_CONFIG", codex_home / "config.toml")),
        pi_theme=Path(os.environ.get("PI_THEME", pi_agent_home / "themes/dreamcoder.json")),
        pi_settings=Path(os.environ.get("PI_SETTINGS", pi_agent_home / "settings.json")),
        gentle_shell_theme=gentle_shell_home / "themes/dreamcoder.json",
        claude_theme=Path(
            os.environ.get(
                "CLAUDE_THEME",
                Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
                / "themes/dreamcoder.json",
            )
        ).expanduser(),
        gentle_shell_settings=gentle_shell_home / "settings.json",
        ml4w_colors=_ml4w_colors_paths(config_home, data_home),
        ml4w_quickshell_opacity=Path(
            os.environ.get(
                "DREAMCODER_ML4W_QS_OPACITY",
                config_home / "ml4w/settings/quickshell-opacity",
            )
        ),
        ml4w_color_roles=Path(
            os.environ.get("DREAMCODER_ML4W_COLOR_ROLES", config_home / "ml4w/colors")
        ),
        btop_live_theme=Path(
            os.environ.get(
                "DREAMCODER_BTOP_LIVE_THEME", config_home / "btop/themes/dreamcoder.theme"
            )
        ),
        hyprtoolkit=Path(
            os.environ.get("DREAMCODER_HYPRTOOLKIT", config_home / "hypr/hyprtoolkit.conf")
        ),
        zen_profiles=_zen_profiles(Path.home() / ".zen"),
        obsidian_vaults=_obsidian_vaults(config_home / "obsidian/obsidian.json"),
        hypr_dreamcoder_colors=Path(
            os.environ.get("DREAMCODER_HYPR_DC_COLORS", config_home / "hypr/dreamcoder-colors.lua")
        ),
        quickshell_overview_colors=Path(
            os.environ.get(
                "DREAMCODER_QS_OVERVIEW_COLORS",
                data_home / "quickshell-overview/common/Appearance.colors.qml",
            )
        ),
        wallpaper=Path(os.environ.get("DREAMCODER_WALLPAPER", "")),
        tokens_file=Path(
            os.environ.get("DREAMCODER_TOKENS", ROOT / "DreamcoderThemes/dreamcoder/tokens.json")
        ),
        # New targets — all stored in themes/dreamcoder/ by default
        bat_theme_dir=Path(os.environ.get("BAT_THEME_DIR", config_home / "bat/themes")),
        nvim=Path(
            os.environ.get(
                "DREAMCODER_NVIM_THEME",
                dreamcoder_theme.parent.parent
                / "DreamcoderNvim/.config/nvim/colors/dreamcoder.lua",
            )
        ),
        zsh_syntax=Path(
            os.environ.get(
                "DREAMCODER_ZSH_SYNTAX_THEME",
                dreamcoder_theme.parent / "zsh-syntax-highlighting-dreamcoder.zsh",
            )
        ),
        ls_colors=Path(
            os.environ.get(
                "DREAMCODER_LS_COLORS_THEME",
                dreamcoder_theme.parent / "ls-colors-dreamcoder.sh",
            )
        ),
        bat=Path(
            os.environ.get("DREAMCODER_BAT_THEME", dreamcoder_theme.parent / "bat-dreamcoder.sh")
        ),
        delta=Path(
            os.environ.get(
                "DREAMCODER_DELTA_THEME",
                dreamcoder_theme.parent / "delta-dreamcoder.gitconfig",
            )
        ),
        fzf=Path(
            os.environ.get("DREAMCODER_FZF_THEME", dreamcoder_theme.parent / "fzf-dreamcoder.sh")
        ),
        btop=Path(
            os.environ.get(
                "DREAMCODER_BTOP_THEME", dreamcoder_theme.parent / "btop-dreamcoder.theme"
            )
        ),
        dunst=Path(
            os.environ.get(
                "DREAMCODER_DUNST_THEME", dreamcoder_theme.parent / "dunst-dreamcoder.conf"
            )
        ),
        firefox=Path(
            os.environ.get(
                "DREAMCODER_FIREFOX_THEME", dreamcoder_theme.parent / "firefox-dreamcoder.css"
            )
        ),
        obsidian=Path(
            os.environ.get(
                "DREAMCODER_OBSIDIAN_THEME",
                dreamcoder_theme.parent / "obsidian-dreamcoder.css",
            )
        ),
        cava=Path(
            os.environ.get(
                "DREAMCODER_CAVA_THEME", dreamcoder_theme.parent / "cava-dreamcoder.config"
            )
        ),
        # CONFIG explicitly opts in even when absent; CANONICAL/STATE only redirect paths.
        **{
            f"{target}_{kind}": Path(
                os.environ.get(f"DREAMCODER_{target.upper()}_{kind.upper()}", fallback)
            ).expanduser()
            for target, directory, config_name, asset_name in (
                ("gtk3", "gtk-3.0", "gtk.css", "dreamcoder-dark.css"),
                ("gtk4", "gtk-4.0", "gtk.css", "dreamcoder-dark.css"),
                ("qt6ct", "qt6ct", "qt6ct.conf", "colors/dreamcoder-dark.conf"),
            )
            for kind, fallback in (
                ("config", config_home / directory / config_name),
                ("canonical", config_home / directory / asset_name),
                ("state", config_home / "dreamcoder" / f"{target}-ownership.json"),
            )
        },
        **{
            f"{target}_light_{kind}": Path(
                os.environ.get(f"DREAMCODER_{target.upper()}_LIGHT_{kind.upper()}", fallback)
            ).expanduser()
            for target, directory, asset_name in (
                ("gtk3", "gtk-3.0", "dreamcoder-light.css"),
                ("gtk4", "gtk-4.0", "dreamcoder-light.css"),
                ("qt6ct", "qt6ct", "colors/dreamcoder-light.conf"),
            )
            for kind, fallback in (
                ("canonical", config_home / directory / asset_name),
                ("state", config_home / "dreamcoder" / f"{target}-light-ownership.json"),
            )
        },
        # Desktop/WM targets
        hyprland=Path(
            os.environ.get(
                "DREAMCODER_HYPRLAND_THEME",
                dreamcoder_theme.parent / "hyprland.conf",
            )
        ),
        hypr_colors_lua=Path(
            os.environ.get(
                "DREAMCODER_HYPR_COLORS_LUA",
                config_home / "hypr/colors.lua",
            )
        ),
        hypr_colors_conf=Path(
            os.environ.get(
                "DREAMCODER_HYPR_COLORS_CONF",
                config_home / "hypr/colors.conf",
            )
        ),
        waybar=Path(
            os.environ.get(
                "DREAMCODER_WAYBAR_THEME",
                dreamcoder_theme.parent / "waybar.css",
            )
        ),
        waybar_matugen=Path(
            os.environ.get(
                "DREAMCODER_WAYBAR_MATUGEN",
                config_home / "waybar/colors.css",
            )
        ),
        rofi=Path(
            os.environ.get(
                "DREAMCODER_ROFI_THEME",
                dreamcoder_theme.parent / "rofi.rasi",
            )
        ),
        rofi_matugen=Path(
            os.environ.get(
                "DREAMCODER_ROFI_MATUGEN",
                config_home / "rofi/colors.rasi",
            )
        ),
    )


def adaptive_enabled() -> bool:
    return os.environ.get("DREAMCODER_ADAPTIVE", "1") != "0"


def write_repo_enabled() -> bool:
    return os.environ.get("DREAMCODER_WRITE_REPO", "1") != "0"


def write_live_enabled() -> bool:
    """``DREAMCODER_WRITE_LIVE=0`` runs a repo-only sync that never touches ``$HOME``."""
    return os.environ.get("DREAMCODER_WRITE_LIVE", "1") != "0"


def active_mode_state_path() -> Path:
    """Untracked record of the last activated base mode.

    The tracked ``settings.json`` keeps ``terminal.default_mode`` as the user's
    configured preference; activation records the applied mode here instead,
    so a Light/Dark flip never changes a repository-tracked file.
    """
    state_home = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
    return state_home / "dreamcoder" / "theme-mode"


def read_active_mode() -> str | None:
    """Return the last activated mode, falling back to legacy ``settings.json``."""
    try:
        mode = active_mode_state_path().read_text().strip().lower()
    except OSError:
        mode = ""
    if mode in {"dark", "light"}:
        return mode
    # Missing or corrupt state: fall back to the legacy settings.json record.
    from .settings_store import settings_get  # noqa: PLC0415

    legacy = settings_get("terminal.default_mode")
    return legacy if legacy in {"dark", "light"} else None


def write_active_mode(mode: str) -> None:
    if mode not in {"dark", "light"}:
        raise ValueError(f"active mode must be 'dark' or 'light' (got {mode!r})")
    path = active_mode_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{mode}\n")
