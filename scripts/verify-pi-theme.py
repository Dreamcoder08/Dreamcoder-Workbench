#!/usr/bin/env python3
"""Validate Dreamcoder PI CLI theme wiring."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REQUIRED = {
    "accent",
    "border",
    "borderAccent",
    "borderMuted",
    "success",
    "error",
    "warning",
    "muted",
    "dim",
    "text",
    "thinkingText",
    "selectedBg",
    "userMessageBg",
    "userMessageText",
    "customMessageBg",
    "customMessageText",
    "customMessageLabel",
    "toolPendingBg",
    "toolSuccessBg",
    "toolErrorBg",
    "toolTitle",
    "toolOutput",
    "mdHeading",
    "mdLink",
    "mdLinkUrl",
    "mdCode",
    "mdCodeBlock",
    "mdCodeBlockBorder",
    "mdQuote",
    "mdQuoteBorder",
    "mdHr",
    "mdListBullet",
    "toolDiffAdded",
    "toolDiffRemoved",
    "toolDiffContext",
    "syntaxComment",
    "syntaxKeyword",
    "syntaxFunction",
    "syntaxVariable",
    "syntaxString",
    "syntaxNumber",
    "syntaxType",
    "syntaxOperator",
    "syntaxPunctuation",
    "thinkingOff",
    "thinkingMinimal",
    "thinkingLow",
    "thinkingMedium",
    "thinkingHigh",
    "thinkingXhigh",
    "bashMode",
}

theme = json.loads(Path(sys.argv[1]).read_text())
settings = json.loads(Path(sys.argv[2]).read_text())
assert theme.get("name") == "dreamcoder" and set(theme.get("colors", {})) == REQUIRED
# Must match PI_THEME_PAIR in src/dreamcoder_theme/writers.py (pinned by
# tests/test_verify_pi_theme.py): Pi picks the light or dark half itself.
assert settings.get("theme") == "dreamcoder-light/dreamcoder-dark"
