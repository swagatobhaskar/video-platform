# ==========================================
# Configuration
# ==========================================
DOMAIN ?= itcreators.in
EMAIL  ?= bhaskarswagato@gmail.com

COMPOSE = docker compose
DEV_FILES = --env-file ./video-api/.env -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.monitoring.yml

PROD_FILES = --env-file ./.env -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.monitoring.yml

CERTBOT = $(COMPOSE) $(PROD_FILES) run --rm --entrypoint certbot certbot

CERT_ARGS = certonly --webroot -w /var/www/certbot --cert-name $(DOMAIN) --expand \
			-d $(DOMAIN) -d $(WWW) --email $(EMAIL) --agree-tos --no-eff-email

# ==========================================
# Development
# ==========================================
.PHONY: dev
dev:
	$(COMPOSE) $(DEV_FILES) up

.PHONY: dev-d
dev-d:
	$(COMPOSE) $(DEV_FILES) up -d

.PHONY: build
build:
	$(COMPOSE) $(DEV_FILES) build

.PHONY: rebuild
rebuild:
	$(COMPOSE) $(DEV_FILES) build --no-cache

# # docker compose --env-file ./video-api/.env -f docker-compose.yml -f docker-compose.dev.yml up --build
# docker compose --env-file ./video-api/.env -f docker-compose.yml -f docker-compose.dev.yml up --build --remove-orphans
# docker compose --env-file ./video-api/.env -f docker-compose.yml -f docker-compose.dev.yml exec backend pytest -v

.PHONY: down
down:
	$(COMPOSE) $(DEV_FILES) down

.PHONY: stop
stop:
	$(COMPOSE) $(DEV_FILES) stop

.PHONY: start
start:
	$(COMPOSE) $(DEV_FILES) start

.PHONY: logs
logs:
	$(COMPOSE) $(DEV_FILES) logs -f

.PHONY: backend-logs
backend-logs:
	$(COMPOSE) $(DEV_FILES) logs -f backend

.PHONY: exec-pg-db
exec-pg-db:
	$(COMPOSE) $(DEV_FILES) exec -it database psql -U swagato -d postgres

.PHONY: exec-db
exec-db:
	$(COMPOSE) $(DEV_FILES) exec -it database psql -U swagato -d videodevdb

.PHONY: ps
ps:
	$(COMPOSE) $(DEV_FILES) ps

# With Monitoring
.PHONY: dev-monitoring
dev-monitoring:
	docker compose --env-file ./video-api/.env -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.monitoring.yml up

# ==========================================
# Alembic
# ==========================================
.PHONY: migrate
migrate:
	$(COMPOSE) $(DEV_FILES) exec backend alembic upgrade head

.PHONY: migration
migration:
	@test -n "$(msg)" || (echo "Usage: make migration msg=\"add email to users\"" && exit 1)
	$(COMPOSE) $(DEV_FILES) exec backend alembic revision --autogenerate -m "$(msg)"

.PHONY: migration-history
migration-history:
	$(COMPOSE) $(DEV_FILES) exec backend alembic history

.PHONY: migration-current
migration-current:
	$(COMPOSE) $(DEV_FILES) exec backend alembic current

# ==========================================
# Backend
# ==========================================
.PHONY: shell
shell:
	$(COMPOSE) $(DEV_FILES) exec backend bash

.PHONY: test
test:
	$(COMPOSE) $(DEV_FILES) exec backend pytest -v

# ==========================================
# Production (run on the droplet; images are built by GitHub Actions)
# ==========================================
.PHONY: prod-pull prod-up deploy prod-down prod-migrate prod-logs prod-ps
prod-pull:
# Docker keeps layers it has already downloaded, so a retry only fetches what's missing.
# COMPOSE_PARALLEL_LIMIT=1 pulls one image at a time. That's easier on both memory and the connection.
	@for i in 1 2 3 4; do \
	  COMPOSE_PARALLEL_LIMIT=1 $(COMPOSE) $(PROD_FILES) pull && exit 0; \
	  echo "pull failed (attempt $$i/4), retrying in 15s..."; sleep 15; \
	done; exit 1

# For local testing: docker compose --env-file ./video-api/.env -f docker-compose.yml -f docker-compose.prod.yml up
# or if `env_file:` is added in the compose, place the env file at that location and don't use --env-file locally.
# In that case, simply use: docker compose -f docker-compose.yml -f docker-compose.prod.yml up
prod-up:
	$(COMPOSE) $(PROD_FILES) up -d --no-build --remove-orphans

# Pull new images and restart what changed
deploy: prod-pull prod-up
	# nginx.conf is a bind-mounted file; a replaced file needs a recreate to be seen
	$(COMPOSE) $(PROD_FILES) up -d --no-build --no-deps --force-recreate nginx
	$(COMPOSE) $(PROD_FILES) ps
	docker image prune -f

prod-down:
	$(COMPOSE) $(PROD_FILES) down

prod-migrate:
	$(COMPOSE) $(PROD_FILES) run --rm migrate

prod-logs:
	$(COMPOSE) $(PROD_FILES) logs -f

prod-ps:
	$(COMPOSE) $(PROD_FILES) ps

# ======================================
# Certbot
# ======================================
.PHONY: prod-cert-test prod-cert prod-reload
prod-cert-test:
	$(CERTBOT) $(CERT_ARGS) --dry-run

prod-cert:
	$(CERTBOT) $(CERT_ARGS)

prod-reload:
	$(COMPOSE) $(PROD_FILES) exec nginx nginx -s reload

# ======================================
# Help
# ======================================
.PHONY: help
help:
	@echo "Development:"
	@echo "  make dev                     Start development environment"
	@echo "  make dev-d                   Start development in background"
	@echo "  make build                   Build development images"
	@echo "  make rebuild                 Rebuild without cache"
	@echo "  make down                    Stop development environment"
	@echo "  make logs                    Follow all logs"
	@echo "  make backend-logs            Follow backend logs"
	@echo "  make shell                   Open backend shell"
	@echo "  make test                    Run tests"
	@echo ""
	@echo "Alembic:"
	@echo "  make migration msg=\"...\"   Generate migration"
	@echo "  make migrate                 Apply migrations"
	@echo "  make migration-current       Show current revision"
	@echo "  make migration-history       Show migration history"
	@echo ""
	@echo "Production:"
	@echo "  make prod-build              Build production images"
	@echo "  make deploy                  Deploy"
	@echo "  make prod-migrate            Run production migrations"
	@echo "  make prod-down               Stop production"
	@echo "  make prod-logs               Follow production logs"
    