SHELL := /bin/bash
BACKEND := backend
FRONTEND := frontend
UV := uv --directory $(BACKEND)
MODULOS ?=

.DEFAULT_GOAL := help
.PHONY: help install install-backend install-frontend dev dev-backend dev-frontend build bundle exe test lint variantes migrate format clean

help: ## Muestra esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: install-backend install-frontend ## Instala dependencias de backend y frontend

install-backend: ## Crea el entorno virtual e instala las dependencias Python
	$(UV) sync --extra dev

install-frontend: ## Instala las dependencias Node
	cd $(FRONTEND) && npm install

dev: ## Levanta backend y frontend en modo desarrollo
	@echo "Backend en http://127.0.0.1:8000 | Frontend en http://127.0.0.1:5173"
	@trap 'kill 0' EXIT; \
	$(UV) run uvicorn app.main:app --reload --port 8000 & \
	cd $(FRONTEND) && npm run dev & \
	wait

dev-backend: ## Levanta solo el backend con recarga
	$(UV) run uvicorn app.main:app --reload --port 8000

dev-frontend: ## Levanta solo el frontend
	cd $(FRONTEND) && npm run dev

build: ## Compila la SPA hacia backend/static
	cd $(FRONTEND) && npm run build

bundle: ## Genera el ejecutable portable en backend/dist (requiere Node/npm)
	cd $(BACKEND) && uv run python build_exe.py

exe: bundle ## Alias de bundle

test: ## Ejecuta los tests del backend (pytest) y del frontend (vitest)
	$(UV) run pytest
	cd $(FRONTEND) && npm test

lint: ## Comprueba el estilo del backend y el tipado del frontend
	$(UV) run ruff check .
	cd $(FRONTEND) && npm run type-check

format: ## Formatea el código Python
	$(UV) run ruff format .
	$(UV) run ruff check --fix .

migrate: ## Aplica las migraciones de Alembic
	$(UV) run alembic upgrade head

variantes: ## Verifica que la app funciona sin los módulos indicados (uso: make variantes MODULOS="audit users")
	$(UV) run python "$(CURDIR)/scripts/verificar_variantes.py" $(if $(MODULOS),--sin $(MODULOS))

clean: ## Elimina artefactos de compilación y cachés
	rm -rf $(BACKEND)/static $(FRONTEND)/dist
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name .pytest_cache -prune -exec rm -rf {} +
	find . -type d -name .ruff_cache -prune -exec rm -rf {} +
