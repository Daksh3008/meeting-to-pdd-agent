# =============================================================================
# Meeting to PDD Agent - Makefile
# =============================================================================

.PHONY: help install install-dev test lint format clean docker-build docker-run

PYTHON := python3
PIP := pip3
DOCKER_IMAGE := meeting-to-pdd-agent
DOCKER_TAG := latest

# Default target
help:
	@echo "Meeting to PDD Agent - Available Commands"
	@echo "=========================================="
	@echo ""
	@echo "Setup Commands:"
	@echo "  make install        - Install production dependencies"
	@echo "  make install-dev    - Install development dependencies"
	@echo "  make setup          - Setup project directories and configs"
	@echo ""
	@echo "Development Commands:"
	@echo "  make test           - Run tests"
	@echo "  make test-cov       - Run tests with coverage"
	@echo "  make lint           - Run linters"
	@echo "  make format         - Format code with black"
	@echo "  make type-check     - Run type checking with mypy"
	@echo ""
	@echo "Processing Commands:"
	@echo "  make process FILE=path/to/video.mp4  - Process a video file"
	@echo "  make process-dir DIR=path/to/videos/ - Process all videos in directory"
	@echo ""
	@echo "Docker Commands:"
	@echo "  make docker-build   - Build Docker image"
	@echo "  make docker-run     - Run Docker container"
	@echo "  make docker-compose - Run with docker-compose"
	@echo ""
	@echo "Maintenance Commands:"
	@echo "  make clean          - Clean generated files"
	@echo "  make clean-all      - Clean all including models"
	@echo ""

# =============================================================================
# Setup
# =============================================================================

install:
	$(PIP) install -r requirements.txt

install-dev: install
	$(PIP) install -r requirements-dev.txt

setup:
	mkdir -p data/input data/output data/intermediate data/models logs
	cp -n .env.example .env 2>/dev/null || true
	@echo "Project setup complete. Edit .env to configure API keys."

# =============================================================================
# Development
# =============================================================================

test:
	$(PYTHON) -m pytest tests/ -v

test-cov:
	$(PYTHON) -m pytest tests/ -v --cov=src --cov-report=html --cov-report=term

lint:
	flake8 src/ --max-line-length=100
	pylint src/ --disable=C,R

format:
	black src/ tests/ --line-length=100
	isort src/ tests/ --profile=black

type-check:
	mypy src/ --ignore-missing-imports

# =============================================================================
# Processing
# =============================================================================

process:
	@if [ -z "$(FILE)" ]; then \
		echo "Error: FILE parameter required"; \
		echo "Usage: make process FILE=path/to/video.mp4"; \
		exit 1; \
	fi
	$(PYTHON) main.py "$(FILE)" -o data/output/

process-dir:
	@if [ -z "$(DIR)" ]; then \
		echo "Error: DIR parameter required"; \
		echo "Usage: make process-dir DIR=path/to/videos/"; \
		exit 1; \
	fi
	$(PYTHON) main.py "$(DIR)" -o data/output/

# =============================================================================
# Docker
# =============================================================================

docker-build:
	docker build -t $(DOCKER_IMAGE):$(DOCKER_TAG) .

docker-run:
	docker run --rm \
		--env-file .env \
		-v $(PWD)/data/input:/app/data/input \
		-v $(PWD)/data/output:/app/data/output \
		-v $(PWD)/logs:/app/logs \
		$(DOCKER_IMAGE):$(DOCKER_TAG) \
		data/input/ -o data/output/

docker-compose:
	docker-compose up --build

# =============================================================================
# Maintenance
# =============================================================================

clean:
	rm -rf __pycache__ .pytest_cache .coverage htmlcov
	rm -rf src/__pycache__ src/*/__pycache__
	rm -rf tests/__pycache__ tests/*/__pycache__
	rm -rf build/ dist/ *.egg-info

clean-all: clean
	rm -rf data/intermediate/*
	rm -rf data/models/*
	rm -rf logs/*
	@echo "All generated files cleaned."

# =============================================================================
# Utilities
# =============================================================================

check-deps:
	@echo "Checking dependencies..."
	@which ffmpeg >/dev/null && echo "✓ ffmpeg installed" || echo "✗ ffmpeg not found"
	@$(PYTHON) --version
	@$(PIP) --version

install-ffmpeg:
	@echo "Installing ffmpeg..."
	@if command -v apt-get >/dev/null; then \
		sudo apt-get update && sudo apt-get install -y ffmpeg; \
	elif command -v brew >/dev/null; then \
		brew install ffmpeg; \
	elif command -v choco >/dev/null; then \
		choco install ffmpeg; \
	else \
		echo "Please install ffmpeg manually"; \
	fi
