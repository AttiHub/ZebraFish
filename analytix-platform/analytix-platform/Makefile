.PHONY: run test seed migrate lint clean

run:
	flask run --debug

test:
	pytest tests/ -v

seed:
	python scripts/seed_db.py

migrate:
	flask db migrate -m "auto"
	flask db upgrade

lint:
	ruff check app/ tests/
	ruff format --check app/ tests/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache htmlcov .coverage

docker-up:
	docker-compose up -d --build

docker-down:
	docker-compose down -v

worker:
	celery -A app.services.scheduler.celery worker --loglevel=info
