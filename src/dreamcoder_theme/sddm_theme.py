"""Render the Dreamcoder SDDM theme files for one mode.

Usage: python -m dreamcoder_theme.sddm_theme {dark|light} OUTPUT_DIR
Used by scripts/install-sddm-theme.sh, which installs the result as root.
"""

from __future__ import annotations

import sys
from pathlib import Path

from .palette import TOKENS_FILE, mode_palette
from .renderers_sddm import sddm_metadata_content, sddm_theme_conf_content


def build_theme(mode: str, output: Path, tokens_file: Path = TOKENS_FILE) -> None:
    """Write theme.conf and metadata.desktop for ``mode`` into ``output``."""
    palette = mode_palette(mode, tokens_file)
    output.mkdir(parents=True, exist_ok=True)
    (output / "theme.conf").write_text(sddm_theme_conf_content(palette))
    (output / "metadata.desktop").write_text(sddm_metadata_content())


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    try:
        build_theme(argv[1], Path(argv[2]))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
