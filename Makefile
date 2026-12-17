INFISICAL = infisical run --env=dev --path=/ --
FLASK = uv run --env-file .env flask
COMPOSE = docker compose --env-file .env -f docker-compose.dev.yml

.PHONY: dev dev\:infisical migrate migrate\:infisical up up\:infisical down down\:infisical

dev\:infisical migrate\:infisical: FLASK = $(INFISICAL) uv run --no-env-file flask
up\:infisical down\:infisical: COMPOSE = $(INFISICAL) docker compose --env-file /dev/null -f docker-compose.dev.yml

dev dev\:infisical:
	$(FLASK) run --host=0.0.0.0 --port=4000

migrate migrate\:infisical:
	$(FLASK) db upgrade

up up\:infisical:
	$(COMPOSE) up --build

down down\:infisical:
	$(COMPOSE) down
