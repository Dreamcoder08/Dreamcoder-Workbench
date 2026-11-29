import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_markdown_links", ROOT / "scripts" / "validate-markdown-links.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_repo_scratch_dir_is_out_of_scope():
    assert not MODULE.in_scope(ROOT / ".tmp" / "clone" / "README.md", include_archived=False)


def test_regular_docs_stay_in_scope():
    assert MODULE.in_scope(ROOT / "docs" / "configuration" / "ml4w.md", include_archived=False)
