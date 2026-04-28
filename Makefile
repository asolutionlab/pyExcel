.PHONY: install install-dev test format run

install:
	pip install .

install-dev:
	pip install -e ".[dev]"

test:
	pytest -q

format:
	black .

run:
	pyexcel_gui
