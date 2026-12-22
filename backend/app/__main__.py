"""Starts the app with `python -m app`. It listens only on this laptop."""

import uvicorn

from app.config import get_settings

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=get_settings().port)
