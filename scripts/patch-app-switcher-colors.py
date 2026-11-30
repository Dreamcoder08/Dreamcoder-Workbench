#!/usr/bin/env python3
"""Make hypr-app-switcher (ALT+Tab) follow Dreamcoder Dark and Light.

Upstream reads only its accent from ~/.config/ml4w/colors/primary and draws
everything else as white overlays on a hardcoded warm-black panel, so Light
mode kept a dark switcher. This patch adds three colours read from ML4W's
colors.json (written by the Dreamcoder sync) and routes the literals through
them: white overlays become overlays of the mode's text colour, the panel and
thumbnail plates take the mode's surface.

Idempotent: a patched file is left alone. If an upstream anchor is missing
the file is left untouched with a warning, never half-patched.

Usage: patch-app-switcher-colors.py [AppSwitcher.qml]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MARKER = "// Dreamcoder: mode colours, see scripts/patch-app-switcher-colors.py"
DEFAULT = Path.home() / ".local/share/hypr-app-switcher/modules/appswitcher/AppSwitcher.qml"

ACCENT_LINE = '    property color accentColor: "#ffb4a4"\n'
READER = f"""
    {MARKER}
    property color dcSurface: "#000000"
    property color dcText: "#e6e6e6"
    property color dcMuted: "#c7c7c7"

    Process {{
        id: dcThemeReader
        command: ["cat", Quickshell.env("HOME") + "/.config/ml4w/colors/colors.json"]
        running: true
        stdout: StdioCollector {{
            onStreamFinished: {{
                try {{
                    var c = JSON.parse(this.text);
                    switcherScope.dcSurface = c.surface;
                    switcherScope.dcText = c.on_surface;
                    switcherScope.dcMuted = c.on_surface_variant;
                }} catch (e) {{
                    console.log("Dreamcoder colours unavailable: " + e);
                }}
            }}
        }}
    }}
"""

# (upstream text, replacement, expected occurrences)
LITERALS = (
    (
        "Qt.rgba(0.08, 0.06, 0.06, 0.88)",
        "Qt.rgba(switcherScope.dcSurface.r, switcherScope.dcSurface.g,"
        " switcherScope.dcSurface.b, 0.88)",
        1,
    ),
    ('color: "#f5ece8"', "color: switcherScope.dcText", 1),
    ('color: "#080606"', "color: switcherScope.dcSurface", 1),
    (
        'cardDelegate.isSelected ? "#ffffff" : "#ded6d2"',
        "cardDelegate.isSelected ? switcherScope.dcText : switcherScope.dcMuted",
        1,
    ),
    (
        "                themeReader.running = true;\n",
        "                themeReader.running = true;\n                dcThemeReader.running = true;\n",
        1,
    ),
)
WHITE_OVERLAY = re.compile(r"Qt\.rgba\(1\.0, 1\.0, 1\.0, ([0-9.]+)\)")
TEXT_OVERLAY = (
    r"Qt.rgba(switcherScope.dcText.r, switcherScope.dcText.g, switcherScope.dcText.b, \1)"
)


def patch(text: str) -> str | None:
    """Return the patched text, or None when an upstream anchor is missing."""
    if text.count(ACCENT_LINE) != 1 or not WHITE_OVERLAY.search(text):
        return None
    if any(text.count(old) != count for old, _, count in LITERALS):
        return None
    text = text.replace(ACCENT_LINE, ACCENT_LINE + READER, 1)
    for old, new, _ in LITERALS:
        text = text.replace(old, new)
    return WHITE_OVERLAY.sub(TEXT_OVERLAY, text)


def main(argv: list[str]) -> int:
    target = Path(argv[1]) if len(argv) > 1 else DEFAULT
    if not target.is_file():
        print("✓ app switcher absent, skipped")
        return 0
    text = target.read_text()
    if MARKER in text:
        print("✓ app switcher colours already current")
        return 0
    patched = patch(text)
    if patched is None:
        print(f"⚠ app switcher layout not recognised, left untouched: {target}", file=sys.stderr)
        return 0
    target.write_text(patched)
    print(f"✓ app switcher follows Dreamcoder Dark and Light: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
