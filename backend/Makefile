.PHONY: install run seed reset-db test health clean

install:
	python3 -m venv venv
	. venv/bin/activate && pip install --upgrade pip && pip install -r requirements-dev.txt

run:
	. venv/bin/activate && python run.py

seed:
	. venv/bin/activate && flask --app run init-local

reset-db:
	rm -f instance/cx_ai.db
	. venv/bin/activate && flask --app run init-local

test:
	. venv/bin/activate && python -m pytest tests/ -v

health:
	curl -s http://localhost:5000/api/v1/health

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
