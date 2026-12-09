PYTHON ?= python3
VENV_DIR ?= .venv
VENV_PYTHON := $(VENV_DIR)/bin/python
VENV_PIP := $(VENV_PYTHON) -m pip
ARGS ?=

FLAKE8_EXCLUDE := .venv,venv,.git,__pycache__
MYPY_EXCLUDE := (^|/)(\.venv|venv)/

.PHONY: venv install install-gui run debug clean lint lint-strict

venv:
	@if [ ! -x "$(VENV_PYTHON)" ]; then $(PYTHON) -m venv $(VENV_DIR); fi

install: venv
	$(VENV_PIP) install --upgrade pip
	$(VENV_PIP) install -r requirements.txt

install-gui: venv
	$(VENV_PIP) install --upgrade pip
	$(VENV_PIP) install -r requirements-gui.txt

run:
	$(VENV_PYTHON) main.py $(ARGS)

debug:
	$(VENV_PYTHON) -m pdb main.py $(ARGS)

lint:
	$(VENV_DIR)/bin/flake8 --exclude=$(FLAKE8_EXCLUDE) .
	$(VENV_DIR)/bin/mypy . --exclude '$(MYPY_EXCLUDE)' --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(VENV_DIR)/bin/flake8 --exclude=$(FLAKE8_EXCLUDE) .
	$(VENV_DIR)/bin/mypy . --exclude '$(MYPY_EXCLUDE)' --strict

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type f -name "*.py[co]" -delete
	rm -rf $(VENV_DIR) .mypy_cache .pytest_cache .coverage
