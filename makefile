sync:
	uv sync

run:
	uv run main.py

migrate:
	uv run alembic revision --autogenerate -m "$(if $(m),$(m),initial_schema)"

apply-migrate:
	uv run alembic upgrade head

rollback:
	uv run alembic downgrade $(if $(to),$(to),-1)

docker-up:
	docker compose up -d --build
	
docker-down:
	docker compose down