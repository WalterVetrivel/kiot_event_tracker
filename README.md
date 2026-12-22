# KIOT Event Tracker

Records college events from proposal to final report. This is a demo that runs on one laptop with sample data.

## Start it

You need [Python](https://www.python.org/downloads/) 3.11 or later and [Node.js](https://nodejs.org/) 22.17 or later.

Double-click `start.cmd`. The first start takes a few minutes, because it installs packages and builds the web app. The app then opens at <http://localhost:8000>.

The first start also creates `.env`, which holds your settings and keys. It is never committed.

## Sample data

The first start fills the database with sample departments, clubs, people and 45 events. Only the CSE HOD is a real person. To go back to the starting data:

```powershell
cd backend
..\.venv\Scripts\python -m app.seed --reset
```

This saves a backup to `data/backups` first, and works while the app is running.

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

The first `npm test` needs a browser: run `npx playwright install chromium` once.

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
