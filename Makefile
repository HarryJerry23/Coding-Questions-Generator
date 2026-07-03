.PHONY: help install backend web dev ingest run test clean

# Sample session used by the ingest/run convenience targets
SAMPLE ?= tool_calling_v3
PY     ?= data/samples/$(SAMPLE)/session_code.py
MD     ?= data/samples/$(SAMPLE)/reading_material.md

help:
	@echo "Targets:"
	@echo "  install   Install backend (pip install -e .) and web deps"
	@echo "  backend   Run FastAPI backend (uvicorn --reload) on :8000"
	@echo "  web       Run Next.js dev server on :3000"
	@echo "  dev       Run backend + web together"
	@echo "  ingest    Ingest the \$$SAMPLE session (default: $(SAMPLE))"
	@echo "  run       Run the pipeline headlessly for \$$SAMPLE"
	@echo "  test      Run pytest"
	@echo "  clean     Remove caches and generated output"

install:
	pip install -e .
	cd web && npm install

backend:
	uvicorn api.main:app --reload

web:
	cd web && npm run dev

# Run both (backend in background, web in foreground). Ctrl-C stops web; then: kill %1
dev:
	uvicorn api.main:app --reload & cd web && npm run dev

ingest:
	python main.py ingest --session-id $(SAMPLE) --session-number 1 --py $(PY) --md $(MD)

run:
	python main.py run --session-id $(SAMPLE) --session-number 1 --py $(PY) --md $(MD) --toughness MEDIUM

test:
	pytest tests/

clean:
	find . -path ./.venv -prune -o -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
	find . -path ./.venv -prune -o -name '*.pyc' -delete 2>/dev/null || true
	rm -rf output/* && touch output/.gitkeep
	rm -rf web/.next
