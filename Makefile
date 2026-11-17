.PHONY: dev down lint test typecheck compose-config

dev:
	docker compose --profile dev up --build

down:
	docker compose --profile dev down

lint:
	docker compose --profile dev run --rm api ruff check .
	docker compose --profile dev run --rm web npm run lint

typecheck:
	docker compose --profile dev run --rm api mypy app
	docker compose --profile dev run --rm web npm run typecheck

test:
	docker compose --profile dev run --rm api pytest
	docker compose --profile dev run --rm web npm test -- --run

compose-config:
	docker compose --profile dev config --quiet
