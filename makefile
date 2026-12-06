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

test:
	uv run pytest -v

make-kabum:
	[ -n "$$(docker ps -q)" ] && docker stop $$(docker ps -q) || echo "Nenhum contêiner ativo para parar."; \
	[ -n "$$(docker ps -a -q)" ] && docker rm $$(docker ps -a -q) || echo "Nenhum contêiner para remover."; \
	[ -n "$$(docker images -a -q)" ] && docker rmi $$(docker images -a -q) -f || echo "Nenhuma imagem para remover."; \
	docker image prune -f