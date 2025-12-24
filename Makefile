.PHONY: help setup up down build clean test eval seed

help: ## Show this help
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Initial setup - copy .env and build
	cp .env.example .env
	docker compose build

up: ## Start all services
	docker compose up -d

down: ## Stop all services  
	docker compose down

build: ## Build all services
	docker compose build

clean: ## Clean up containers and volumes
	docker compose down -v --remove-orphans
	docker system prune -f

test: ## Run tests
	docker compose exec api python -m pytest tests/

eval: ## Run evaluation harness
	docker compose exec api python eval/run.py

seed: ## Seed synthetic data
	docker compose exec api python -m apps.api.seed_synthetic

logs: ## Show logs for all services
	docker compose logs -f

demo: setup up seed eval ## Full demo - setup, start, seed data, and run eval