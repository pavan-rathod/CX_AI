# CX AI - roadmap

## Done (this iteration)
- [x] Backend boots locally: SQLite + in-memory cache, no Kafka / Redis / Postgres needed
- [x] Live pipeline: feedback -> sentiment + emotion + root cause -> auto ticket -> churn score -> realtime alert
- [x] Rule-based NLP and playbook answers (upgrade paths: nlp-service, transformers, Ollama, ChromaDB)
- [x] Tickets API + page, Feedback page (single + CSV import), Knowledge Base page, Settings page
- [x] Demo seed data (users for every role, 90 feedback items, tickets, KB articles, churn scores)
- [x] API smoke tests (pytest) and helper unit tests (jest)

- [x] Insights Studio: any-format file -> executive dashboard (sentiment, issues, churn signals, solutions) with 8 industry packs

## Next
- [ ] Insights Studio: background processing + progress bar for very large files; upload your own category list per company
- [ ] Insights Studio: scheduled / emailed executive report (server-side PDF), compare two analyses over time
- [ ] Insights Studio: transformer-based sentiment and issue classification as an optional upgrade (evaluate against a labelled set first)
- [ ] Kafka path: a backend consumer for `cx.feedback.processed` (producer + nlp-service exist, the return leg does not)
- [ ] Run and harden `services/nlp-service`, `services/ml-service` (not executed during this iteration)
- [ ] `services/rag-service` has config/chunking only - no app.py or Dockerfile yet
- [ ] Real ML churn / escalation / CSAT models in ml-service (replace the `heuristic-v1` scorer in `app/services/predictions.py`)
- [ ] Alembic migrations (`flask db init && flask db migrate`) before moving to PostgreSQL in production
- [ ] Admin pages (users, tenants, system health) - the API already exists under /api/v1/admin
- [ ] Reports (weekly leader / executive PDF) - `Report` model exists, no endpoint yet
- [ ] Token revocation (Redis blocklist) and password-reset flow
- [ ] Frontend: ticket reassignment UI, agent workload view, dark mode
