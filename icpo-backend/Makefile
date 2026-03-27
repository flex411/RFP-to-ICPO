.PHONY: setup seed run reset

VENV = .venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip
UVICORN = $(VENV)/bin/uvicorn
ALEMBIC = $(VENV)/bin/alembic

setup:
	@echo "Creating virtual environment..."
	@python3 -m virtualenv $(VENV) 2>/dev/null || virtualenv $(VENV)
	@echo "Installing dependencies..."
	$(PIP) install -q -r requirements.txt
	@echo "Running database migrations..."
	$(ALEMBIC) upgrade head
	@echo "Setup complete."

seed:
	$(PYTHON) scripts/seed_data.py

run:
	$(UVICORN) app.main:app --reload --host 0.0.0.0 --port 8000

reset:
	@echo "Deleting database..."
	@rm -f data/icpo.db
	@echo "Running migrations..."
	$(ALEMBIC) upgrade head
	@echo "Re-seeding..."
	$(PYTHON) scripts/seed_data.py
	@echo "Reset complete."
