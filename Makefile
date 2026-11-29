.PHONY: help setup dev test lint build eval audit deploy

PYTHON ?= python
NPM ?= npm
GCP_PROJECT_ID ?= your-gcp-project-id
GCP_REGION ?= asia-south1
SERVICE_NAME ?= saans-app

help: ## Show available Makefile targets
	@echo "Saans ('breath') — Available Make Targets:"
	@echo "  make setup   - Install Python (.[dev]) and Node dependencies"
	@echo "  make dev     - Run FastAPI backend server on http://127.0.0.1:8080"
	@echo "  make lint    - Run ruff, mypy --strict, eslint, tsc --noEmit, and prettier"
	@echo "  make test    - Run pytest, vitest + jest-axe, and 16 golden evals"
	@echo "  make eval    - Run the 16 golden evaluation scenarios standalone"
	@echo "  make build   - Build production frontend assets and Docker container"
	@echo "  make audit   - Run pip-audit and npm audit for dependency vulnerabilities"
	@echo "  make deploy  - Build and deploy container to Google Cloud Run"

setup:
	$(PYTHON) -m pip install -e ".[dev]"
	$(NPM) install

dev:
	$(PYTHON) -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8080

lint:
	$(PYTHON) -m ruff check backend tests evals
	$(PYTHON) -m mypy backend tests evals
	$(NPM) run lint
	$(NPM) run typecheck
	$(NPM) run format:check

test:
	$(PYTHON) -m pytest
	$(NPM) test
	$(PYTHON) -m evals.run_evals

eval:
	$(PYTHON) -m evals.run_evals

build:
	$(NPM) run build
	docker build -t $(SERVICE_NAME):latest .

audit:
	$(PYTHON) -m pip_audit -r requirements.txt
	$(NPM) audit --omit=dev

deploy:
	gcloud builds submit --tag $(GCP_REGION)-docker.pkg.dev/$(GCP_PROJECT_ID)/cloud-run-source-deploy/$(SERVICE_NAME):latest
	gcloud run deploy $(SERVICE_NAME) \
		--image $(GCP_REGION)-docker.pkg.dev/$(GCP_PROJECT_ID)/cloud-run-source-deploy/$(SERVICE_NAME):latest \
		--region $(GCP_REGION) \
		--platform managed \
		--allow-unauthenticated \
		--min-instances 0 \
		--max-instances 10 \
		--concurrency 80 \
		--port 8080 \
		--set-env-vars APP_ENV=production,GCP_PROJECT_ID=$(GCP_PROJECT_ID),ENABLE_SECRET_MANAGER=true
