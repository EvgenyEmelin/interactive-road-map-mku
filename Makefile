.PHONY: help up down logs migrate migrate-roads migrate-infra migrate-docs migrate-all ps shell-roads shell-infra shell-docs

help:
	@echo "up             — поднять всё (с override)"
	@echo "down           — остановить"
	@echo "logs           — логи всех сервисов"
	@echo "ps             — статус контейнеров"
	@echo "migrate-roads  — alembic upgrade head для roads"
	@echo "migrate-infra  — alembic upgrade head для infrastructure"
	@echo "migrate-docs   — alembic upgrade head для documents"
	@echo "migrate-all    — все три миграции"

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

ps:
	docker compose ps

migrate-roads:
	docker compose run --rm roads alembic upgrade head

migrate-infra:
	docker compose run --rm infrastructure alembic upgrade head

migrate-docs:
	docker compose run --rm documents alembic upgrade head

migrate-all: migrate-roads migrate-infra migrate-docs

shell-roads:
	docker compose exec roads bash

shell-infra:
	docker compose exec infrastructure bash

shell-docs:
	docker compose exec documents bash

