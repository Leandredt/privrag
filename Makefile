.PHONY: install install-all check test lint db-up db-down serve demo

install:        ## core + dev tools
	pip install -e ".[dev]"

install-all:    ## everything (embeddings, BEIR, server, demo)
	pip install -e ".[dev,embed,eval,server,client]"

check:          ## S1 go/no-go: encrypted scoring works on this machine?
	python -m privrag.check

test:
	pytest

lint:
	ruff check . && ruff format --check .

db-up:
	docker compose up -d

db-down:
	docker compose down

serve:
	uvicorn privrag.server.app:app --reload

demo:
	streamlit run src/privrag/client/app.py
