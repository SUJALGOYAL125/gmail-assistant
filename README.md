# Local AI Gmail Assistant

Reads Gmail, classifies emails with a local AI model, saves job details to SQLite and Excel, and drafts replies that are sent only after approval.

Built with step-by-step help from Claude.

## Features
- Email classification and job detail extraction (Ollama, qwen3.5:4b)
- Duplicate protection using Gmail message IDs
- Draft, edit, approve and send, with resume attached
- FastAPI backend, Streamlit dashboard and background sync

## Stack
Python, Gmail API (OAuth 2.0), Ollama, FastAPI, Streamlit, SQLite, SQLAlchemy, Pandas, APScheduler

## Setup
1. `python -m venv venv` and `.\venv\Scripts\Activate.ps1`
2. `pip install -r requirements.txt`
3. Install Ollama, then `ollama pull qwen3.5:4b`
4. Enable the Gmail API, create a Desktop OAuth client and save it as `credentials.json`
5. Create `.env` containing `ASSISTANT_KEY=<a long random string>`
6. Add your `resume.pdf` and set `MY_NAME` in `drafts.py`

## Run
- `uvicorn api:app`
- `streamlit run dashboard.py --server.address 127.0.0.1`

## Limitations
- Checks the 50 latest inbox emails
- Single user, runs locally
- Jobs inside job-alert digests are not extracted
- Google test mode requires logging in again about every 7 days