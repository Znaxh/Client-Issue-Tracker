.PHONY: setup migrate seed test run-api run-dashboard run-all lint format down logs

setup:
	uv venv
	uv sync

migrate:
	uv run alembic upgrade head

seed:
	uv run python scripts/seed_data.py

test:
	uv run pytest -q

run-api:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-dashboard:
	uv run streamlit run dashboard/streamlit_app.py

run-all:
	docker compose up --build

down:
	docker compose down -v

logs:
	docker compose logs -f --tail=200

lint:
	uv run ruff check .

format:
	uv run ruff format .
	uv run ruff check --fix .
