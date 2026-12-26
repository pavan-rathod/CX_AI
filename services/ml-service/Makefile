# ---------------------------------
# MAKEFILE 
# ---------------------------------

install: \tpython3 -m venv venv
\t. venv/bin/activate && pip install -r requirements.txt 

run: 
\t. venv/bin/activate && DISABLE_KAFKA=true python app.py 

test:
\t. venv/bin/activate && python -m pytest tests/ -v 

health:
\tcurl -s http://localhost:5002/health | python3 -m json.tool 

predict-churn:
\tcurl -s -X POST http://localhost:5002/predict/churn \\ 
\t -H "Content-Type: application/json" \\ 
\t -d \'{"user_stats":
{"avg_sentiment_score":0.2, "negative_feedback_count":8, "total_feedback_count":10, "escalation_count":3, "unresolved_ticket_count":2, "resolved_ticket_count":1, "avg_resolution_time_hours":72, "days_since_last_contact":25, "days_since_first_contact":120, "complaint_rate_7d":0.8, "complaint_rate_30d":0.6, "avg_emotion_score":0.2, "critical_ticket_count":1, "csat_score":0.3}}\'
\\
\t | python3 -m json.tool 

retrain:
\tcurl -s -X POST http://localhost:5002/retrain \\
\t -H "Content-Type: application/json" \\ 
\t -d \'{"model_type":"all"}\' | python3 -m json.tool

clean:
\tfind . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true 
