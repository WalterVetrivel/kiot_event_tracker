# KIOT Event Tracker

Records college events from proposal to final report. This is a demo that runs on one laptop with sample data.

## Start it

You need [Python](https://www.python.org/downloads/) 3.11 or later and [Node.js](https://nodejs.org/) 22.17 or later.

Double-click `start.cmd`. The first start takes a few minutes, because it installs packages and builds the web app. The app then opens at <http://localhost:8000>.

To read scanned files, also install [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) in its usual folder, or set `TESSERACT_PATH` in `.env`. Everything else works without it. Restart the app afterwards, and it reads the waiting scans.

The first start also creates `.env`, which holds your settings and keys. It is never committed.

## Set up the assistant

The assistant answers questions about events and their files, makes reports, and prepares changes for you to approve. It uses Groq or Ollama, and each person switches between them at the top of the assistant.

- **Groq:** get a free key at <https://console.groq.com/keys>, put it after `GROQ_API_KEY=` in `.env`, and restart the app. The parts of files that a question needs are sent to Groq, but attendance sheets never are. The free plan allows about 100 requests a day, and one question takes two or three.
- **Ollama:** install [Ollama](https://ollama.com/download) and a model that supports tools, such as `ollama pull qwen3:8b`. Nothing leaves the laptop. A model needs about as much free memory as its download size, so choose a smaller one if answers fail or take too long.

Files are searched by their words and by their meaning. The model for searching by meaning, about 70 MB, is downloaded to `data/models` the first time the app starts with an internet connection. Until then, files are searched by words only. The same is true on Python 3.15 and later, which the library for this does not support yet.

To check how well a model answers, let it answer 20 questions about a copy of the sample data:

```powershell
cd backend
..\.venv\Scripts\python -m app.score
..\.venv\Scripts\python -m app.score --model qwen3:8b
```

The first line scores Groq and the second a local model. The goal is 18 right answers. Groq's run uses about half of a day's free requests.

## Sample data

The first start fills the database with sample departments, clubs, people and 45 events, with files that include six scans. Only the CSE HOD is a real person. To go back to the starting data, or to add the sample files to a database from before they existed:

```powershell
cd backend
..\.venv\Scripts\python -m app.seed --reset
```

This saves a backup of the database and files to `data/backups` first, and works while the app is running.

## Work on it

Run these in two terminals, after one normal start:

```powershell
cd backend
..\.venv\Scripts\python -m uvicorn app.main:create_app --factory --reload
```

```powershell
cd frontend
npm run dev
```

Before opening a pull request:

```powershell
cd backend
..\.venv\Scripts\python -m pytest
..\.venv\Scripts\python -m ruff check .

cd ..\frontend
npm run check
npm run build
npm test
```

The first `npm test` needs a browser: run `npx playwright install chromium` once. The tests use a stand-in for Groq and Ollama, so they need no key, and Node.js 22.18 or later.

The shared colours, buttons, modal and messages are shown at <http://localhost:8000/style-guide>.

After changing an API route, run `npm run api-types` in `frontend` to update the front end's types.

After changing the packages in `backend/pyproject.toml`, update the pinned versions with [uv](https://docs.astral.sh/uv/):

```powershell
uv pip compile pyproject.toml --extra dev --universal --python-version 3.11 -o requirements.txt
```

## Where things are

| Folder | Contents |
|---|---|
| `backend/` | FastAPI app and its tests |
| `frontend/` | Svelte app |
| `prototype/` | The first HTML prototype, for reference |
| `data/` | Database, uploaded files and backups. Not in Git. |
| `tasks.md` | What is built and what comes next |
