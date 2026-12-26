# CX AI - Customer Sentiment Insights & Proactive Repair


Flask API + React dashboard that turns customer feedback into sentiment, emotion, root cause,
tickets, churn risk and AI-suggested resolutions.

```
frontend/   React 18 + MUI + Redux Toolkit + Recharts   -> http://localhost:3000
backend/    Flask 3 + SQLAlchemy 2 + JWT + Socket.IO     -> http://localhost:5000/api/v1
services/   optional nlp / ml / rag microservices (heavy AI, not needed to run the app)
```

## Run it locally (no Docker, no Postgres, no Kafka)

**Backend** (Python 3.10+; tested layout for 3.12)
```bash
cd backend
python3 -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py                                           # creates SQLite DB + demo data on first boot
```
Check: <http://localhost:5000/api/v1/health>

**Frontend** (Node 18+), in a second terminal
```bash
cd frontend
npm install
npm start
```
Open <http://localhost:3000> and use the demo buttons on the login page, or sign in with
`<role>@demo.cx` / `Demo@1234` where role is `customer`, `agent`, `team_leader`, `manager`, `executive`, `admin`.

Reset the demo data: `cd backend && make reset-db` (or delete `backend/instance/cx_ai.db` and restart).

## Try the flow
1. Sign in as **agent** in one browser window and **customer** in another (private window).
2. As the customer open **Feedback**, submit: *"Payment failed three times but money was deducted."*
3. The analysis appears instantly, a ticket is opened and routed to the least-busy agent, the
   agent gets a live notification, and the customer's churn score is recalculated (Executive dashboard).
4. As the agent open **Tickets** -> the ticket -> *AI reply*, add a comment, set it to *resolved*.

## Insights Studio (executive dashboard from any feedback file)
For team leaders, managers, executives and admins: upload a file of customer feedback and get one visual dashboard
with the sentiment, the problems customers report, who may leave, and a recommended solution for every issue.

1. Sign in as `executive@demo.cx` (or manager / team leader / admin) and open **Insights Studio**.
2. Drop a file: **CSV, TSV, TXT, JSON / JSON Lines or Excel (.xlsx)**. Try `sample_data/telecom_feedback.csv` (also `.xlsx`, `.json`, `.txt`) or `sample_data/ecommerce_reviews.csv`.
3. Confirm what was detected: the feedback column, optional date, rating and customer-ID columns, and the **industry** (auto-detected or chosen).
4. Click **Analyze**. Any column names work. Other columns such as Region, Plan or Channel become automatic "sentiment by segment" charts.

The dashboard shows: executive summary, KPIs (net sentiment, % negative, who may leave, urgent issues), sentiment trend, biggest problems,
emotions, a churn-risk section with the customers to contact first, a priority action plan, every problem with its recommended solution
(actions, owner, timeline, KPI), what customers like, most-mentioned words, breakdowns by segment and a searchable table of every comment.
Use **Export CSV** for the analysed data and **Print / Save PDF** for a board-ready copy.

Industry packs: Telecom & Internet, Banking & Finance, E-commerce & Retail, Healthcare, Travel & Hospitality, Software / SaaS, Utilities & Energy,
and a General pack for any other business. To add or edit issue categories and solutions, change `backend/app/services/insights/taxonomy.py`.

| Setting | Default | Meaning |
|---|---|---|
| `INSIGHTS_MAX_ROWS` | 50000 | rows analysed per upload (extra rows are ignored with a notice) |
| `MAX_UPLOAD_MB` | 16 | maximum upload size |
| `USE_OLLAMA` | false | let a local LLM polish the executive summary (numbers unchanged) |

How it works: rule-based and explainable. Sentiment and emotion come from the built-in engine; the issue category from industry keyword / phrase rules;
churn intent from phrases such as "switch to another provider" or "port out" (negations like "I would never switch" are ignored); the solution comes from the
playbook of that issue category. It does not use a trained model, so review results before acting on them.

## Settings (backend/.env)
| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | SQLite file | `postgresql://cxai_user:cxai_pass@localhost:5432/cxai_db` after `docker compose up -d` |
| `REDIS_URL` | empty | cache + rate-limit storage |
| `PROCESSING_MODE` | `inline` | `kafka` publishes to Kafka (falls back to inline if unreachable) |
| `USE_NLP_SERVICE` | false | call `services/nlp-service` over HTTP |
| `NLP_USE_TRANSFORMERS` | false | RoBERTa in-process (`pip install -r requirements-ml.txt`) |
| `USE_OLLAMA` / `RAG_USE_VECTOR_DB` | false | Llama answers / ChromaDB search |
| `ALLOW_SELF_ROLE_SELECTION` | true | lets Register pick a staff role (demo only, never admin) |

## Tests
```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest tests/ -v
cd frontend && npm test
```

## API map (`/api/v1`)
`auth` register / login / refresh / me · `feedback` ingest / bulk / list · `sentiment` analyze / summary ·
`tickets` list / detail / patch / comments · `dashboard` customer / agent / leader / executive / trends ·
`predictions` churn / batch · `insights` preview / analyze / runs / items / export · `rag` resolve / suggest-reply / search / documents / ingest-doc · `admin` users / tenants / health

## Notes
- `backend/.env` ships with development placeholders only. It is git-ignored; never commit real secrets.
- The built-in NLP is a transparent rule-based engine so everything works offline. It is a demo-grade
  baseline - switch on transformers or the nlp-service for production-quality accuracy.
- See `TODO.md` for the roadmap and known gaps.
