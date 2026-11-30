.PHONY: install test coverage build clean lint python-lint shell-lint type-check format adr

# uv owns the environment; every Python target runs through `uv run` so no
# shell activation is required and the versions come from uv.lock.
install:
	uv sync

test:
	uv run pytest tests/ -v

coverage:
	uv run pytest tests/ --cov=dreamcoder_theme --cov-report=term-missing

build:
	uv run python -m build

clean:
	rm -rf dist/ build/ *.egg-info/ src/*.egg-info/

lint: python-lint shell-lint type-check

python-lint:
	uv run ruff check src/ tests/
	uv run ruff format --check src/ tests/

shell-lint:
	find scripts/ -name '*.sh' -exec shellcheck --shell=bash {} +

type-check:
	# Same pinned mypy, stubs and config as the commit hook; no global mypy needed.
	uv run pre-commit run mypy --all-files

format:
	uv run ruff format src/ tests/

adr:
	@echo "=== Architecture Decision Records ==="
	@ls docs/adr/*.md | while read f; do \
		echo "  $$(basename $$f) — $$(head -3 "$$f" | tail -1)"; \
	done
	@echo "Total: $$(ls docs/adr/*.md 2>/dev/null | wc -l) ADRs"
