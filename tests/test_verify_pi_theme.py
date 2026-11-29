import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dreamcoder_theme.writers import PI_THEME_PAIR

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "scripts" / "verify-pi-theme.py"
LIGHT_THEME = ROOT / "DreamcoderPi" / ".pi" / "agent" / "themes" / "dreamcoder-light.json"


class VerifyPiThemeTest(unittest.TestCase):
    def run_verify(self, settings_theme: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as tmp:
            theme = json.loads(LIGHT_THEME.read_text())
            theme["name"] = "dreamcoder"
            theme_path = Path(tmp) / "dreamcoder.json"
            theme_path.write_text(json.dumps(theme))
            settings_path = Path(tmp) / "settings.json"
            settings_path.write_text(json.dumps({"theme": settings_theme}))
            return subprocess.run(
                [sys.executable, str(VERIFY), str(theme_path), str(settings_path)],
                capture_output=True,
                text=True,
                check=False,
            )

    def test_accepts_the_light_dark_pair_the_sync_writes(self) -> None:
        result = self.run_verify(PI_THEME_PAIR)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_a_foreign_theme(self) -> None:
        result = self.run_verify("catppuccin")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
