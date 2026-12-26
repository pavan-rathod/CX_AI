install:
	python3 -m venv venv
	. venv/bin/activate && pip install -r requirements.txt
	. venv/bin/activate && python -m spacy download en_core_web_lg

run:
	. venv/bin/activate && python app.py

run-consumer:
	. venv/bin/activate && python processors/kafka_consumer.py

test:
	. venv/bin/activate && python -m pytest tests/ -v

test-quick:
	. venv/bin/activate && DISABLE_KAFKA=true python -m pytest tests/ -v --tb=short

health:
	curl -s http://localhost:5001/health | python3 -m json.tool

analyze:
	curl -s -X POST http://localhost:5001/analyze \
		-H "Content-Type: application/json" \
		-d '{"feedback_id":"test","text":"Payment failed and money was deducted!"}' \
		| python3 -m json.tool

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true