# Folio

Folio is a small personal reading list. Save an article, tag it, and mark it as you go. Articles can be grouped into reading lists, and you can keep highlights on an article.

## Backend

From `backend/`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API listens on http://127.0.0.1:8000. Articles are stored in `backend/folio.db`. Set `FOLIO_DB` to use a different SQLite file.

## Frontend

From `frontend/`, in another shell:

```bash
npm install
npm run dev
```

Open http://127.0.0.1:5173. The dev server proxies `/api` to http://127.0.0.1:8000.

## Tests

From `backend/`, with the virtualenv activated:

```bash
pytest
```
