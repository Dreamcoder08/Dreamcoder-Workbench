"""Tests for the dreamcoder_theme.writers module."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from dreamcoder_theme.writers import (
    PI_THEME_PAIR,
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


class TestWriteIfChanged:
    def test_creates_new_file(self, tmp_path: Path) -> None:
        path = tmp_path / "new.txt"
        assert write_if_changed(path, "hello") is True
        assert path.read_text() == "hello\n"

    def test_skips_identical_content(self, tmp_path: Path) -> None:
        path = tmp_path / "same.txt"
        path.write_text("hello\n")
        assert write_if_changed(path, "hello") is False
        assert path.read_text() == "hello\n"

    def test_updates_different_content(self, tmp_path: Path) -> None:
        path = tmp_path / "diff.txt"
        path.write_text("old\n")
        assert write_if_changed(path, "new") is True
        assert path.read_text() == "new\n"

    def test_creates_parent_directories(self, tmp_path: Path) -> None:
        path = tmp_path / "a" / "b" / "deep.txt"
        assert write_if_changed(path, "deep") is True
        assert path.read_text() == "deep\n"

    def test_rewrites_file_without_trailing_newline(self, tmp_path: Path) -> None:
        """Files missing the final newline are normalized on the next write."""
        path = tmp_path / "legacy.txt"
        path.write_text("hello")
        assert write_if_changed(path, "hello") is True
        assert path.read_text() == "hello\n"

    def test_collapses_multiple_trailing_newlines(self, tmp_path: Path) -> None:
        path = tmp_path / "spaces.txt"
        assert write_if_changed(path, "a\n\n\n") is True
        assert path.read_text() == "a\n"

    def test_strips_trailing_whitespace_on_last_line(self, tmp_path: Path) -> None:
        path = tmp_path / "trail.txt"
        assert write_if_changed(path, "a\n  ") is True
        assert path.read_text() == "a\n"

    def test_empty_content_skipped(self, tmp_path: Path) -> None:
        path = tmp_path / "empty.txt"
        assert write_if_changed(path, "") is False
        assert not path.exists()

    def test_replace_symlink_fsyncs_before_replace(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Atomic replacement flushes and fsyncs the temp file before renaming."""
        path = tmp_path / "ownership.json"
        events: list[str] = []
        real_fsync = os.fsync
        real_replace = Path.replace

        def tracked_fsync(fd: int) -> None:
            events.append("fsync")
            real_fsync(fd)

        def tracked_replace(self: Path, target: Path) -> Path:
            events.append("replace")
            return real_replace(self, target)

        monkeypatch.setattr(os, "fsync", tracked_fsync)
        monkeypatch.setattr(Path, "replace", tracked_replace)

        assert write_if_changed(path, '{"version": 1}', replace_symlink=True) is True
        assert events == ["fsync", "replace"]
        assert path.read_text() == '{"version": 1}\n'


class TestValidStarship:
    def test_returns_true_when_starship_not_installed(self, tmp_path: Path) -> None:
        path = tmp_path / "starship.toml"
        path.write_text("[gcloud]\nformat = '☁️ '")
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(shutil, "which", lambda _: None)
            assert valid_starship(path) is True

    def test_valid_config_returns_true(self, tmp_path: Path) -> None:
        path = tmp_path / "starship.toml"
        path.write_text("[gcloud]\nformat = '☁️ '")
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(shutil, "which", lambda cmd: "/usr/bin/starship")

            def fake_run(*args, **kwargs):
                class Result:
                    returncode = 0

                return Result()

            mp.setattr(subprocess, "run", fake_run)
            assert valid_starship(path) is True

    def test_invalid_config_returns_false(self, tmp_path: Path) -> None:
        path = tmp_path / "starship.toml"
        path.write_text("invalid[[[\n")
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(shutil, "which", lambda cmd: "/usr/bin/starship")

            def fake_run(*args, **kwargs):
                class Result:
                    returncode = 1

                return Result()

            mp.setattr(subprocess, "run", fake_run)
            assert valid_starship(path) is False


class TestWriteVariantFiles:
    def test_writes_all_variants(self, tmp_path: Path) -> None:
        def builder(variant: dict[str, str]) -> str:
            return f"bg={variant['bg']}\nfg={variant['fg']}\n"

        base = tmp_path / "themes"
        results = write_variant_files(
            base,
            {"dark": "dark.theme", "light": "light.theme"},
            builder,
            {"dark": {"bg": "black", "fg": "white"}, "light": {"bg": "white", "fg": "black"}},
        )
        assert results == [True, True]
        assert (base / "dark.theme").read_text() == "bg=black\nfg=white\n"
        assert (base / "light.theme").read_text() == "bg=white\nfg=black\n"

    def test_skips_unchanged(self, tmp_path: Path) -> None:
        def builder(variant: dict[str, str]) -> str:
            return f"x={variant['x']}\n"

        base = tmp_path / "themes"
        (base / "dark.theme").parent.mkdir(parents=True, exist_ok=True)
        (base / "dark.theme").write_text("x=1\n")
        results = write_variant_files(
            base,
            {"dark": "dark.theme", "light": "light.theme"},
            builder,
            {"dark": {"x": "1"}, "light": {"x": "2"}},
        )
        assert results == [False, True]


class TestWriteOpencodeTui:
    def test_creates_new_file(self, tmp_path: Path) -> None:
        path = tmp_path / "tui.json"
        assert write_opencode_tui(path) is True
        data = json.loads(path.read_text())
        assert data["$schema"] == "https://opencode.ai/tui.json"
        assert data["theme"] == "dreamcoder"

    def test_preserves_existing_schema(self, tmp_path: Path) -> None:
        path = tmp_path / "tui.json"
        path.write_text(json.dumps({"$schema": "https://custom.ai/tui.json"}))
        assert write_opencode_tui(path) is True
        data = json.loads(path.read_text())
        assert data["$schema"] == "https://custom.ai/tui.json"
        assert data["theme"] == "dreamcoder"

    def test_no_change_when_already_correct(self, tmp_path: Path) -> None:
        path = tmp_path / "tui.json"
        path.write_text(
            json.dumps({"$schema": "https://opencode.ai/tui.json", "theme": "dreamcoder"}, indent=2)
            + "\n"
        )
        assert write_opencode_tui(path) is False

    def test_handles_corrupted_json(self, tmp_path: Path) -> None:
        path = tmp_path / "tui.json"
        path.write_text("{bad json}")
        assert write_opencode_tui(path) is True
        data = json.loads(path.read_text())
        assert data["theme"] == "dreamcoder"


class TestCleanupOpencodeThemes:
    def test_removes_other_json_files(self, tmp_path: Path) -> None:
        target = tmp_path / "keep.json"
        target.write_text("{}")
        other = tmp_path / "other.json"
        other.write_text("{}")
        assert cleanup_opencode_themes(target) is True
        assert target.exists()
        assert not other.exists()

    def test_noop_when_only_target(self, tmp_path: Path) -> None:
        target = tmp_path / "only.json"
        target.write_text("{}")
        assert cleanup_opencode_themes(target) is False

    def test_honors_env_var(self, tmp_path: Path) -> None:
        target = tmp_path / "keep.json"
        target.write_text("{}")
        other = tmp_path / "other.json"
        other.write_text("{}")
        with pytest.MonkeyPatch.context() as mp:
            mp.setenv("DREAMCODER_CLEAN_OPENCODE_THEMES", "0")
            assert cleanup_opencode_themes(target) is False
        assert other.exists()

    def test_handles_nonexistent_parent(self, tmp_path: Path) -> None:
        target = tmp_path / "solo.json"
        target.write_text("{}")
        assert cleanup_opencode_themes(target) is False


class TestEnsureCodexThemeConfig:
    def test_creates_new_file(self, tmp_path: Path) -> None:
        path = tmp_path / "config.toml"
        assert ensure_codex_theme_config(path) is True
        content = path.read_text()
        assert "[tui]" in content
        assert 'theme = "Dreamcoder"' in content

    def test_no_change_when_correct(self, tmp_path: Path) -> None:
        path = tmp_path / "config.toml"
        path.write_text('[tui]\ntheme = "Dreamcoder"\n')
        assert ensure_codex_theme_config(path) is False

    def test_adds_theme_to_existing_tui_section(self, tmp_path: Path) -> None:
        path = tmp_path / "config.toml"
        path.write_text("[tui]\nfont_size = 14\n")
        assert ensure_codex_theme_config(path) is True
        content = path.read_text()
        assert 'theme = "Dreamcoder"' in content
        assert "font_size = 14" in content

    def test_adds_tui_section_when_missing(self, tmp_path: Path) -> None:
        path = tmp_path / "config.toml"
        path.write_text('[general]\nkey = "val"\n')
        assert ensure_codex_theme_config(path) is True
        content = path.read_text()
        assert "[tui]" in content
        assert 'theme = "Dreamcoder"' in content

    def test_noop_when_theme_in_tui_section(self, tmp_path: Path) -> None:
        path = tmp_path / "config.toml"
        path.write_text('[tui]\ntheme = "Other"\n')
        assert ensure_codex_theme_config(path) is False


class TestEnsurePiThemeSettings:
    def test_creates_new_file(self, tmp_path: Path) -> None:
        path = tmp_path / "pi.json"
        assert ensure_pi_theme_settings(path) is True
        data = json.loads(path.read_text())
        assert data["theme"] == PI_THEME_PAIR

    def test_no_change_when_correct(self, tmp_path: Path) -> None:
        path = tmp_path / "pi.json"
        path.write_text(json.dumps({"theme": PI_THEME_PAIR}, indent=2) + "\n")
        assert ensure_pi_theme_settings(path) is False

    def test_migrates_single_theme_selection(self, tmp_path: Path) -> None:
        path = tmp_path / "pi.json"
        path.write_text(json.dumps({"theme": "dreamcoder"}))
        assert ensure_pi_theme_settings(path) is True
        data = json.loads(path.read_text())
        assert data["theme"] == PI_THEME_PAIR

    def test_overwrites_different_theme(self, tmp_path: Path) -> None:
        path = tmp_path / "pi.json"
        path.write_text(json.dumps({"theme": "other"}))
        assert ensure_pi_theme_settings(path) is True
        data = json.loads(path.read_text())
        assert data["theme"] == PI_THEME_PAIR

    def test_handles_corrupted_json(self, tmp_path: Path) -> None:
        path = tmp_path / "pi.json"
        path.write_text("{corrupt}")
        assert ensure_pi_theme_settings(path) is True
        data = json.loads(path.read_text())
        assert data["theme"] == PI_THEME_PAIR


class TestEnsureKittyUiInclude:
    def test_noop_when_file_missing(self, tmp_path: Path) -> None:
        path = tmp_path / "nonexistent.conf"
        assert ensure_kitty_ui_include(path) is False

    def test_appends_include_line(self, tmp_path: Path) -> None:
        path = tmp_path / "kitty.conf"
        path.write_text("font_size 14\n")
        assert ensure_kitty_ui_include(path) is True
        content = path.read_text()
        assert "include dreamcoder-ui.conf" in content

    def test_no_change_when_already_present(self, tmp_path: Path) -> None:
        path = tmp_path / "kitty.conf"
        path.write_text("include dreamcoder-ui.conf\n")
        assert ensure_kitty_ui_include(path) is False


class TestUpdateGhosttyTheme:
    """The Ghostty selector is the stable ``dreamcoder`` alias in both modes."""

    def test_noop_when_file_missing(self, tmp_path: Path) -> None:
        path = tmp_path / "ghostty.conf"
        assert update_ghostty_theme(path, "dark") is False

    @pytest.mark.parametrize("mode", ["dark", "light"])
    def test_appends_stable_alias(self, tmp_path: Path, mode: str) -> None:
        path = tmp_path / "ghostty.conf"
        path.write_text("[theme]\n")
        assert update_ghostty_theme(path, mode) is True
        assert path.read_text() == "[theme]\n\n# Theme\ntheme = dreamcoder\n"

    @pytest.mark.parametrize("mode", ["dark", "light"])
    def test_no_change_when_alias_present(self, tmp_path: Path, mode: str) -> None:
        path = tmp_path / "ghostty.conf"
        path.write_text("theme = dreamcoder\n")
        assert update_ghostty_theme(path, mode) is False

    def test_replaces_legacy_mode_suffixed_selector(self, tmp_path: Path) -> None:
        path = tmp_path / "ghostty.conf"
        path.write_text("theme = dreamcoder-dark\n")
        assert update_ghostty_theme(path, "dark") is True
        assert path.read_text() == "theme = dreamcoder\n"

    def test_updates_existing_theme_line(self, tmp_path: Path) -> None:
        path = tmp_path / "ghostty.conf"
        path.write_text("theme = old-theme\n")
        assert update_ghostty_theme(path, "dark") is True
        assert path.read_text() == "theme = dreamcoder\n"

    def test_leaves_opacity_and_other_theme_keys_alone(self, tmp_path: Path) -> None:
        path = tmp_path / "ghostty.conf"
        original = "window-theme = ghostty\ntheme = dreamcoder\nbackground-opacity = 1.00\n"
        path.write_text(original)
        # Opacity/blur come from the theme file; only the selector is owned.
        assert update_ghostty_theme(path, "light") is False
        assert path.read_text() == original


class TestUpdateZellijConfig:
    """The Zellij selector is the stable ``dreamcoder`` name in both modes."""

    def test_noop_when_file_missing(self, tmp_path: Path) -> None:
        path = tmp_path / "config.kdl"
        assert update_zellij_config(path, "dark") is False

    @pytest.mark.parametrize("mode", ["dark", "light"])
    def test_appends_stable_theme_when_missing(self, tmp_path: Path, mode: str) -> None:
        path = tmp_path / "config.kdl"
        path.write_text("some_setting true\n")
        assert update_zellij_config(path, mode) is True
        assert path.read_text() == 'some_setting true\ntheme "dreamcoder"\n'

    @pytest.mark.parametrize("mode", ["dark", "light"])
    def test_no_change_when_correct(self, tmp_path: Path, mode: str) -> None:
        path = tmp_path / "config.kdl"
        path.write_text('theme "dreamcoder"\n')
        assert update_zellij_config(path, mode) is False

    @pytest.mark.parametrize("legacy", ["old-theme", "dreamcoder-dark", "dreamcoder-light"])
    def test_replaces_existing_theme(self, tmp_path: Path, legacy: str) -> None:
        path = tmp_path / "config.kdl"
        path.write_text(f'theme "{legacy}"\n')
        assert update_zellij_config(path, "dark") is True
        assert path.read_text() == 'theme "dreamcoder"\n'


class TestUpdateWarpSettings:
    def test_creates_new_file(self, tmp_path: Path) -> None:
        path = tmp_path / "settings.toml"
        assert update_warp_settings(path, "dark") is True
        content = path.read_text()
        assert "[appearance.window]" in content
        assert "override_opacity = 100" in content
        assert "override_blur = 20" in content
        assert "override_blur_texture = true" in content

    def test_sets_light_mode(self, tmp_path: Path) -> None:
        path = tmp_path / "settings.toml"
        assert update_warp_settings(path, "light") is True
        content = path.read_text()
        assert "override_opacity = 96" in content
        assert "override_blur = 1" in content
        assert "override_blur_texture = false" in content

    def test_no_change_when_correct(self, tmp_path: Path) -> None:
        path = tmp_path / "settings.toml"
        content = (
            "[appearance.window]\n"
            "override_opacity = 100\n"
            "override_blur = 20\n"
            "override_blur_texture = true\n"
        )
        path.write_text(content)
        assert update_warp_settings(path, "dark") is False

    def test_replaces_existing_section(self, tmp_path: Path) -> None:
        path = tmp_path / "settings.toml"
        path.write_text(
            "[appearance.window]\n"
            "override_opacity = 50\n"
            "override_blur = 5\n"
            "override_blur_texture = false\n"
        )
        assert update_warp_settings(path, "dark") is True
        content = path.read_text()
        assert "override_opacity = 100" in content

    @pytest.mark.parametrize("mode, opacity", [("dark", 100), ("light", 96)])
    def test_preserves_personal_window_settings(self, tmp_path: Path, mode, opacity) -> None:
        path = tmp_path / "settings.toml"
        path.write_text(
            "# Personal settings\n[appearance.window]\n"
            "# Keep my padding\npadding = 12\noverride_opacity = 76\n"
            "override_blur = 5\noverride_blur_texture = false\n"
            "[other]\nkey = true\n"
        )
        assert update_warp_settings(path, mode) is True
        content = path.read_text()
        assert f"override_opacity = {opacity}\n" in content
        assert "# Keep my padding\npadding = 12\n" in content
        assert content.startswith("# Personal settings\n")
        assert content.endswith("[other]\nkey = true\n")
        assert update_warp_settings(path, mode) is False

    @pytest.mark.parametrize(
        "mode, opacity, blur, texture", [("dark", 100, 20, True), ("light", 96, 1, False)]
    )
    @pytest.mark.parametrize("quote", ['"', "'"])
    @pytest.mark.parametrize(
        "header",
        ["[appearance.window]", '  [appearance."window"]', "\t['appearance'.'window']"],
    )
    def test_quoted_owned_keys(self, tmp_path, mode, opacity, blur, texture, quote, header):
        path = tmp_path / "settings.toml"
        original = (
            f"{header} # window\n"
            "padding = 12 # personal\n"
            f"{quote}override_opacity{quote} =76 # opacity\n"
            f"{quote}override_blur{quote}=5 # blur\n"
            f"{quote}override_blur_texture{quote} = false # texture\n"
            "[other]\nkey = true\n"
        )
        expected = tomllib.loads(original)
        expected["appearance"]["window"].update(
            override_opacity=opacity, override_blur=blur, override_blur_texture=texture
        )
        path.write_text(original)
        assert update_warp_settings(path, mode) is True
        output = path.read_text()
        assert tomllib.loads(output) == expected
        assert output == original.replace("=76 # opacity", f"={opacity} # opacity").replace(
            "=5 # blur", f"={blur} # blur"
        ).replace("= false # texture", f"= {str(texture).lower()} # texture")
        assert update_warp_settings(path, mode) is False
        assert path.read_text() == output

    @pytest.mark.parametrize(
        "mode, opacity, blur, texture", [("dark", 100, 20, True), ("light", 96, 1, False)]
    )
    @pytest.mark.parametrize(
        "following", ["  [other]", "\t[[other]]", "  [appearance.window.child]"]
    )
    @pytest.mark.parametrize("missing", [False, True])
    def test_indented_table_boundaries(
        self, tmp_path, mode, opacity, blur, texture, following, missing
    ):
        path = tmp_path / "settings.toml"
        suffix = f"{following} # preserve\noverride_opacity = 42\noverride_blur = 7\nkey = true\n"
        original = "[appearance.window]\npadding = 12 # personal\n"
        if not missing:
            original += "override_opacity = 76\noverride_blur = 5\noverride_blur_texture = false\n"
        original += suffix
        expected = tomllib.loads(original)
        expected["appearance"]["window"].update(
            override_opacity=opacity, override_blur=blur, override_blur_texture=texture
        )
        path.write_text(original)
        assert update_warp_settings(path, mode) is True
        output = path.read_text()
        assert tomllib.loads(output) == expected
        assert output.endswith(suffix)
        assert "padding = 12 # personal\n" in output
        assert update_warp_settings(path, mode) is False
        assert path.read_text() == output

    @pytest.mark.parametrize("mode", ["dark", "light"])
    @pytest.mark.parametrize(
        "original",
        [
            "appearance.window = { override_opacity = 76 }\n",
            '[appearance.window]\nnote = """\noverride_opacity = 76\n"""\n',
            "[appearance.window]\noverride_opacity = 76\ninvalid =\n",
            '[appearance.window]\n"override_\\u006fpacity" = 76\n',
            'appearance = "personal"\n',
            "[appearance]\nwindow = 76\n",
        ],
    )
    def test_preserves_unsupported_or_invalid_toml(self, tmp_path, original, mode):
        path = tmp_path / "settings.toml"
        path.write_text(original)
        before = path.stat().st_mtime_ns
        with (
            mock.patch("dreamcoder_theme.writers.write_if_changed") as writer,
            pytest.raises(ValueError, match="Warp settings rejected") as exc,
        ):
            update_warp_settings(path, mode)
        assert str(path) in str(exc.value)
        writer.assert_not_called()
        assert path.read_text() == original
        assert path.stat().st_mtime_ns == before

    def test_preserves_other_sections(self, tmp_path: Path) -> None:
        path = tmp_path / "settings.toml"
        path.write_text("[other]\nkey = true\n")
        assert update_warp_settings(path, "dark") is True
        content = path.read_text()
        assert "[other]" in content
        assert "[appearance.window]" in content


# ---------------------------------------------------------------------------
# write_variant_files_and_active delegation tests (T3.3)
# ---------------------------------------------------------------------------

from unittest import mock

from dreamcoder_theme.writers import write_variant_files_and_active


def test_write_variant_files_and_active_delegates(tmp_path: Path) -> None:
    """Helper delegates to write_variant_files then write_if_changed, in order."""
    base = tmp_path / "out"
    names = {"dark": "dark.txt", "light": "light.txt"}
    active = {"bg": "#111"}
    variants = {"dark": {"bg": "#000"}, "light": {"bg": "#fff"}}
    active_path = base / "active.txt"

    def builder(c: dict[str, str]) -> str:
        return f"bg={c['bg']}"

    with (
        mock.patch(
            "dreamcoder_theme.writers.write_variant_files", return_value=[True, False]
        ) as m_wvf,
        mock.patch("dreamcoder_theme.writers.write_if_changed", return_value=True) as m_wic,
    ):
        result = write_variant_files_and_active(base, names, builder, variants, active, active_path)

    m_wvf.assert_called_once_with(base, names, builder, variants)
    m_wic.assert_called_once_with(active_path, builder(active))
    assert result == [True, False, True]


def test_write_variant_files_and_active_returns_false_when_unchanged(
    tmp_path: Path,
) -> None:
    """Active file write returns False when unchanged."""
    base = tmp_path / "out"
    names = {"dark": "dark.txt", "light": "light.txt"}
    active = {"bg": "#111"}
    variants = {"dark": {"bg": "#000"}, "light": {"bg": "#fff"}}
    active_path = base / "active.txt"

    def builder(c: dict[str, str]) -> str:
        return f"bg={c['bg']}"

    with (
        mock.patch("dreamcoder_theme.writers.write_variant_files", return_value=[False, False]),
        mock.patch("dreamcoder_theme.writers.write_if_changed", return_value=False) as m_wic,
    ):
        result = write_variant_files_and_active(base, names, builder, variants, active, active_path)

    m_wic.assert_called_once()
    assert result == [False, False, False]
