PORT ?= 8000

.PHONY: demo check reproduce

demo:  ## Builds the page and opens it on http://localhost:$(PORT)
	cd frontend && npm ci --no-audit --no-fund && npm run build
	uv run --locked --no-dev lettuce serve --port $(PORT)

check:  ## Everything that must pass before publishing
	./check.sh

reproduce:  ## Downloads the photos, trains, measures and writes the model and the report
	uv run --locked --extra training python -m lettuce.training.reproduce
