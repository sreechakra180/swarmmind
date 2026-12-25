.PHONY: up down init dev-backend dev-frontend test lint clean

up:
	docker compose up -d

down:
	docker compose down

init:
	docker compose exec backend python -m scripts.init_db
	docker compose exec backend python -m scripts.seed_knowledge

dev-backend:
	cd backend && uvicorn main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

test:
	cd backend && python -m pytest ../tests -v
	cd frontend && npm test

lint:
	cd backend && ruff check . && mypy .
	cd frontend && npm run lint

format:
	cd backend && ruff format .
	cd frontend && npm run format

logs:
	docker compose logs -f

clean:
	docker compose down -v
	rm -rf frontend/node_modules backend/__pycache__

build:
	docker compose build

restart:
	docker compose restart backend worker

seed:
	docker compose exec backend python -m scripts.seed_knowledge

training-cycle:
	docker compose exec backend python -m scripts.run_training_cycle
