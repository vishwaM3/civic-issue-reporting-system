# 🏛️ CivicAI — AI-Powered Civic Issue Reporting & Prioritization

## What It Does
Citizens report local problems → AI classifies & scores them → Officials resolve by priority.

## Run
```bash
pip install flask
python app.py
# Open http://127.0.0.1:5000
# Click "Load Sample Data" to see the system in action
```

## Project Files
- `app.py`        — Flask server + REST API (6 endpoints)
- `analyzer.py`   — NLP classifier + priority scorer + sentiment
- `data_store.py` — JSON persistence layer
- `ui.html`       — Full web UI (4 tabs)
- `issues.json`   — Auto-created data file

## AI Components (analyzer.py)
1. **classify(text)** — Keyword NLP → 10 categories
2. **priority_score()** — Multi-factor 0–100 score
3. **priority_label()** — Critical / High / Medium / Low
4. **estimated_resolution()** — Days to fix
5. **sentiment()** — Frustrated / Concerned / Neutral / Positive

## API
| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | /api/report | Submit new issue |
| GET  | /api/issues | List (filter + sort) |
| POST | /api/issues/:id/upvote | Community upvote |
| PATCH| /api/issues/:id/status | Update status |
| GET  | /api/analytics | Dashboard data |
| POST | /api/seed | Load 20 sample issues |
