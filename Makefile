PYTHON ?= python3
VENV_DIR ?= .venv
VENV_PYTHON := $(VENV_DIR)/bin/python
VENV_PIP := $(VENV_PYTHON) -m pip
ARGS ?=

.PHONY: venv install run debug clean lint lint-strict

venv:
	@if [ ! -x "$(VENV_PYTHON)" ]; then $(PYTHON) -m venv $(VENV_DIR); fi

install: venv
	$(VENV_PIP) install --upgrade pip
	$(VENV_PIP) install -r requirements.txt

run:
	$(VENV_PYTHON) main.py $(ARGS)

debug:
	$(VENV_PYTHON) -m pdb main.py $(ARGS)

lint:
	$(VENV_DIR)/bin/flake8 .
	$(VENV_DIR)/bin/mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(VENV_DIR)/bin/flake8 .
	$(VENV_DIR)/bin/mypy . --strict

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type f -name "*.py[co]" -delete
	rm -rf $(VENV_DIR) .mypy_cache .pytest_cache .coverage
