.PHONY: install dev web test load docker
install:
	pip install -r requirements-dev.txt && cd web && npm ci
dev:
	uvicorn src.api.main:app --reload --port 8000
web:
	cd web && npm run build
test:
	pytest --cov=src --cov-report=term --cov-report=xml:reports/coverage.xml
load:
	locust -f tests/load/locustfile.py --headless -u 10 -r 2 -t 60s --host $${HOST:-http://localhost:8000} --html reports/load_test.html
docker:
	docker compose up --build
