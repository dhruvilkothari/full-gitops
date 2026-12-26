# Task Management API

## Local setup (WSL)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for the interactive API documentation.

## First exercise

Implement `GET /health` and `GET /ready` in `app/main.py`. Return
`{"status":"healthy"}` and `{"status":"ready"}` respectively.
