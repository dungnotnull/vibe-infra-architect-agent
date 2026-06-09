.PHONY: install dev test lint format clean run scan serve

install:
	pip install -e .

dev:
	pip install -e ".[dev]"

test:
	pytest tests/ -v

lint:
	ruff check src/

format:
	ruff format src/

clean:
	rm -rf build/ dist/ *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +

run:
	vibe-infra generate . --cloud aws --output ./infra-output --write

scan:
	vibe-infra scan .

serve:
	vibe-infra serve --host 0.0.0.0 --port 8000
