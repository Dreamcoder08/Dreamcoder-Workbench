"""Structured health checks for Dreamcoder Dots."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path

from .chrome_theme import argb, chrome_profiles
from .core import (
    VALID_STATUSES,
    command_exists,
    config_home,
    data_home,
    detect_mode_from_file,
    shell_stdout,
)
from .installer import installer_plan
from .palette import mode_palette
from .renderers_sddm import sddm_theme_conf_content


@dataclass(frozen=True)
class HealthCheck:
    name: str
    status: str
    detail: str
    repair: str

    def to_dict(self) -> dict[str, str]:
        if self.status not in VALID_STATUSES:
            raise ValueError(f"Invalid health status: {self.status}")
        return asdict(self)


def summarize_checks(checks: list[dict[str, str]]) -> dict[str, int]:
    return {
        "ok": sum(1 for check in checks if check["status"] == "ok"),
        "warn": sum(1 for check in checks if check["status"] == "warn"),
        "fail": sum(1 for check in checks if check["status"] == "fail"),
        "skip": sum(1 for check in checks if check["status"] == "skip"),
    }


def _check_hypr_colors_loader(ch: Path) -> HealthCheck:
    """Check that Hyprland loads dreamcoder-colors.

    The loader belongs in custom.lua: Dreamcoder generates it and ML4W never
    ships it, so ML4W upgrades that rewrite hyprland.lua cannot drop it. A
    require injected into hyprland.lua is still accepted as a legacy layout.
    """
    hypr = ch / "hypr"
    for candidate in (hypr / "custom.lua", hypr / "hyprland.lua"):
        if candidate.exists() and "dreamcoder-colors" in candidate.read_text(errors="ignore"):
            return HealthCheck(
                name="hyprland dreamcoder import",
                status="ok",
                detail=str(candidate),
                repair="",
            )
    return HealthCheck(
        name="hyprland dreamcoder import",
        status="warn",
        detail=f"no dreamcoder-colors loader in {hypr / 'custom.lua'}",
        repair="scripts/generate-custom-lua.sh (custom.lua loads dreamcoder-colors)",
    )


def _check_ml4w_hooks(ch: Path) -> list[HealthCheck]:
    """Check ML4W integration hooks."""
    ml4w_checks: list[HealthCheck] = []

    ml4w_checks.append(_check_hypr_colors_loader(ch))

    # Btop theme
    btop_theme = ch / "btop" / "themes" / "dreamcoder.theme"
    btop_ok = btop_theme.exists()
    if btop_ok:
        btop_conf = ch / "btop" / "btop.conf"
        if btop_conf.exists():
            btop_theme_ref = "dreamcoder" in btop_conf.read_text(errors="ignore")
            if not btop_theme_ref:
                btop_ok = False
    ml4w_checks.append(
        HealthCheck(
            name="btop dreamcoder theme",
            status="ok" if btop_ok else "warn",
            detail=str(btop_theme) if btop_theme.exists() else "missing",
            repair=(
                "cp DreamcoderThemes/btop-dreamcoder.theme ~/.config/btop/themes/dreamcoder.theme"
            ),
        )
    )

    # Bat theme
    bat_themes = data_home() / "bat" / "themes"
    bat_ok = (bat_themes / "Dreamcoder-Dark.tmTheme").exists()
    if not bat_ok:
        bat_themes_alt = ch / "bat" / "themes"
        bat_ok = (bat_themes_alt / "Dreamcoder-Dark.tmTheme").exists()
    ml4w_checks.append(
        HealthCheck(
            name="bat dreamcoder theme",
            status="ok" if bat_ok else "warn",
            detail="Dreamcoder-Dark.tmTheme" if bat_ok else "missing",
            repair="dreamcoder-theme sync (generates bat themes)",
        )
    )

    # GTK color scheme matches mode
    if command_exists("gsettings"):
        gtk_result = shell_stdout(
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"]
        )
        gtk_prefer_dark = "dark" in (gtk_result.stdout or "").lower()
        current_mode = detect_mode_from_file(ch / "kitty" / "colors-dreamcoder.conf")
        mode_mismatch = (current_mode == "dark" and not gtk_prefer_dark) or (
            current_mode == "light" and gtk_prefer_dark
        )
        ml4w_checks.append(
            HealthCheck(
                name="gtk color scheme",
                status="warn" if mode_mismatch else "ok",
                detail=(gtk_result.stdout or "unknown").strip(),
                repair="gsettings set org.gnome.desktop.interface color-scheme prefer-dark",
            )
        )
    else:
        ml4w_checks.append(
            HealthCheck(
                name="gtk color scheme",
                status="skip",
                detail="gsettings unavailable",
                repair="",
            )
        )

    # Waybar/Rofi colors: a mode symlink or a regular file written by sync.
    ml4w_checks.append(
        _check_colors_file("waybar", ch / "waybar" / "colors.css", "colors-{mode}.css")
    )
    ml4w_checks.append(
        _check_colors_file("rofi", ch / "rofi" / "colors.rasi", "colors-{mode}.rasi")
    )

    return ml4w_checks


def _check_colors_file(comp: str, path: Path, variant: str) -> HealthCheck:
    """Accept a mode symlink or a regular file (sync writes the mode directly)."""
    if path.is_symlink() and path.exists():
        status, detail = "ok", f"{path} -> {path.readlink()}"
    elif path.is_file():
        status, detail = "ok", f"{path} (regular file written by sync)"
    else:
        status, detail = "fail", f"{path} missing"
    return HealthCheck(
        name=f"{comp} colors",
        status=status,
        detail=detail,
        repair=f"dreamcoder sync (or: ln -sf {variant} {path})",
    )


# Firefox keeps profiles under XDG (~/.config/mozilla) or the legacy ~/.mozilla.
_FIREFOX_PROFILE_ROOTS = (".config/mozilla/firefox", ".mozilla/firefox")


def _check_firefox_theme(home: Path) -> HealthCheck:
    """Find the Dreamcoder Firefox theme in any XDG or legacy profile."""
    found = [
        css
        for root in _FIREFOX_PROFILE_ROOTS
        for css in (home / root).glob("*.default*/chrome/dreamcoder*.css")
    ]
    return HealthCheck(
        name="firefox dreamcoder theme",
        status="ok" if found else "warn",
        detail=f"{len(found)} file(s)" if found else "not found",
        repair=(
            "Link DreamcoderThemes/firefox-dreamcoder.css as chrome/dreamcoder.css in "
            "~/.config/mozilla/firefox/<profile>/ and @import it from userChrome.css"
        ),
    )


def _check_optional_themes() -> list[HealthCheck]:
    """Check optional app theme files."""
    opt_checks: list[HealthCheck] = [_check_firefox_theme(Path.home())]

    obsidian_css = Path.home() / ".config/obsidian/dreamcoder.css"
    opt_checks.append(
        HealthCheck(
            name="obsidian dreamcoder theme",
            status="ok" if obsidian_css.exists() else "warn",
            detail="found" if obsidian_css.exists() else "not found",
            repair="Copy DreamcoderThemes/obsidian-dreamcoder.css to ~/.config/obsidian/dreamcoder.css",
        )
    )

    cava_config = config_home() / "cava" / "dreamcoder.config"
    opt_checks.append(
        HealthCheck(
            name="cava dreamcoder config",
            status="ok" if cava_config.exists() else "warn",
            detail="found" if cava_config.exists() else "not found",
            repair="Copy DreamcoderThemes/cava-dreamcoder.config to ~/.config/cava/dreamcoder.config",
        )
    )

    return opt_checks


def _check_sddm_theme(theme_dir: Path) -> HealthCheck:
    """The installed SDDM theme still matches what tokens.json renders."""
    name, repair = "sddm dreamcoder theme", "./scripts/install-sddm-theme.sh --mode dark|light"
    try:
        installed = (theme_dir / "theme.conf").read_text()
    except OSError:
        return HealthCheck(name, "skip", "not installed", repair)
    for mode in ("dark", "light"):
        if installed == sddm_theme_conf_content(mode_palette(mode)):
            return HealthCheck(name, "ok", f"current ({mode})", repair)
    return HealthCheck(name, "warn", "stale: tokens changed since install", repair)


def _check_chrome_theme(chrome_home: Path) -> HealthCheck:
    """Chrome profiles seeded by install-chrome-theme.sh still carry an accent."""
    name, repair = (
        "chrome dreamcoder colour",
        "close Chrome, then ./scripts/install-chrome-theme.sh",
    )
    seeded = [
        p
        for p in chrome_profiles(chrome_home)
        if p.with_name(p.name + ".dreamcoder-backup").exists()
    ]
    if not seeded:
        return HealthCheck(name, "skip", "not installed", repair)
    accents = {argb(mode_palette(mode)["accent"]) for mode in ("dark", "light")}
    drifted = []
    for prefs in seeded:
        try:
            colour = (
                json.loads(prefs.read_text()).get("browser", {}).get("theme", {}).get("user_color2")
            )
        except (OSError, json.JSONDecodeError):
            colour = None
        if colour not in accents:
            drifted.append(prefs.parent.name)
    if drifted:
        return HealthCheck(name, "warn", "off the Dreamcoder accent: " + ", ".join(drifted), repair)
    return HealthCheck(name, "ok", f"{len(seeded)} profile(s) on the Dreamcoder accent", repair)


def _check_system_themes() -> list[HealthCheck]:
    """One-shot installers outside the sync: they drift when tokens change."""
    sddm_dir = Path(
        os.environ.get("DREAMCODER_SDDM_THEME_DIR", "/usr/share/sddm/themes/dreamcoder")
    )
    chrome_home = Path(os.environ.get("CHROME_HOME", config_home() / "google-chrome"))
    return [_check_sddm_theme(sddm_dir), _check_chrome_theme(chrome_home)]


def _check_backup_freshness() -> list[HealthCheck]:
    """Check backup manifest freshness."""
    backups_dir = data_home() / "dreamcoder" / "backups"
    fresh = False
    manifests: list[Path] = []
    if backups_dir.exists():
        manifests = sorted(backups_dir.glob("*/manifest.json"))
        if manifests:
            fresh = True
    return [
        HealthCheck(
            name="backup manifest",
            status="ok" if fresh else "warn",
            detail=f"{len(manifests)} backup(s)" if fresh else "no backups",
            repair="./scripts/dreamcoder backup create --reason doctor",
        )
    ]


def doctor_checks() -> list[HealthCheck]:
    ch = config_home()
    checks: list[HealthCheck] = []
    critical_paths = {
        "kitty config": ch / "kitty",
        "ghostty config": ch / "ghostty",
        "starship config": ch / "starship.toml",
        "fish config": ch / "fish" / "config.fish",
    }
    for name, path in critical_paths.items():
        checks.append(
            HealthCheck(
                name=name,
                status="ok" if path.exists() else "fail",
                detail=str(path),
                repair="./scripts/dreamcoder repair",
            )
        )

    kitty_ui = ch / "kitty" / "dreamcoder-ui.conf"
    duplicate_include = kitty_ui.exists() and any(
        line.strip() == "include colors-dreamcoder.conf"
        for line in kitty_ui.read_text(errors="ignore").splitlines()
    )
    checks.append(
        HealthCheck(
            name="kitty duplicate color include",
            status="fail" if duplicate_include else "ok",
            detail="dreamcoder-ui.conf must not include colors-dreamcoder.conf after kitty.conf already does",
            repair="./scripts/dreamcoder sync",
        )
    )

    mode = detect_mode_from_file(ch / "kitty" / "colors-dreamcoder.conf")
    checks.append(
        HealthCheck(
            name="active theme mode",
            status="ok" if mode in {"light", "dark"} else "warn",
            detail=mode,
            repair="./scripts/dreamcoder auto",
        )
    )

    checks.append(
        HealthCheck(
            name="starship binary",
            status="ok" if command_exists("starship") else "fail",
            detail=shutil.which("starship") or "missing",
            repair="Install starship, then run ./scripts/dreamcoder repair",
        )
    )
    checks.append(
        HealthCheck(
            name="fish binary",
            status="ok" if command_exists("fish") else "fail",
            detail=shutil.which("fish") or "missing",
            repair="Install fish, then run ./scripts/dreamcoder repair",
        )
    )

    timer_status = "skip"
    timer_detail = "systemctl unavailable"
    if command_exists("systemctl"):
        result = shell_stdout(["systemctl", "--user", "is-active", "dreamcoder-theme-auto.timer"])
        timer_detail = (result.stdout or result.stderr).strip() or "unknown"
        timer_status = "ok" if result.returncode == 0 and timer_detail == "active" else "warn"
    checks.append(
        HealthCheck(
            name="light/dark timer",
            status=timer_status,
            detail=timer_detail,
            repair="systemctl --user enable --now dreamcoder-theme-auto.timer",
        )
    )

    conflicts = installer_plan()["conflicts"]
    checks.append(
        HealthCheck(
            name="installer conflicts",
            status="ok" if not conflicts else "warn",
            detail=f"{len(conflicts)} conflict(s)",
            repair="./scripts/dreamcoder installer plan --json",
        )
    )

    # --- New checks: delegate to helpers ---
    checks.extend(_check_ml4w_hooks(ch))
    checks.extend(_check_optional_themes())
    checks.extend(_check_backup_freshness())
    checks.extend(_check_system_themes())

    return checks


def doctor_report() -> dict[str, object]:
    checks = [check.to_dict() for check in doctor_checks()]
    return {"schema": "dreamcoder.doctor.v1", "summary": summarize_checks(checks), "checks": checks}
