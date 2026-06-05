.PHONY: help install setup test-postgres load-csv dbt-run dbt-test dbt-docs clean

help:
	@echo "Vintage Analysis - Available Commands"
	@echo "====================================="
	@echo ""
	@echo "Setup & Installation:"
	@echo "  make install        - Install Python dependencies"
	@echo "  make setup          - Run interactive setup wizard"
	@echo ""
	@echo "Data Loading:"
	@echo "  make test-postgres  - Test PostgreSQL connection"
	@echo "  make load-csv       - Load CSV files to PostgreSQL"
	@echo ""
	@echo "DBT:"
	@echo "  make dbt-debug      - Run dbt debug"
	@echo "  make dbt-run        - Run dbt transformation"
	@echo "  make dbt-test       - Run dbt tests"
	@echo "  make dbt-docs       - Generate dbt documentation"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean          - Clean dbt artifacts"

install:
	pip install -r requirements.txt

setup:
	python scripts/setup.py

test-postgres:
	python -c "from sqlalchemy import create_engine, text; import yaml; \
	config = yaml.safe_load(open('scripts/config.yaml')); \
	engine = create_engine(config['postgres_url']); \
	conn = engine.connect(); \
	result = conn.execute(text('SELECT version()')); \
	print('✓ Connected to PostgreSQL'); \
	print('  Version:', result.fetchone()[0].split(',')[0])"

load-csv:
	python scripts/load_csv_to_postgres.py --config scripts/config.yaml

dbt-debug:
	dbt debug

dbt-run:
	dbt run

dbt-test:
	dbt test

dbt-docs:
	dbt docs generate
	dbt docs serve

dbt-run-staging:
	dbt run --select staging

dbt-run-intermediate:
	dbt run --select intermediate

dbt-run-marts:
	dbt run --select marts

clean:
	rm -rf target/
	rm -rf dbt_packages/
	rm -rf logs/

.DEFAULT_GOAL := help
