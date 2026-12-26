.PHONY: install data test lint typecheck run docker-build docker-run report all

all: install data lint typecheck test

install:
	pip install --upgrade pip
	pip install -r requirements-dev.txt
	pip install -e .

data:
	python -m edupro.integration

test:
	python -m pytest --cov=src --cov-fail-under=85 tests/

lint:
	python -m ruff check .
	python -m ruff format --check .

typecheck:
	python -m mypy src/

run:
	streamlit run app/streamlit_app.py

docker-build:
	docker build -t edupro-dashboard:latest .

docker-run:
	docker run -p 8501:8501 edupro-dashboard:latest

report:
	python -m edupro.reports_generator
