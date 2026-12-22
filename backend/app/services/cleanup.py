"""Removes what is no longer needed, once a day."""

import time
from pathlib import Path

from sqlalchemy import Engine, delete, select, update
from sqlalchemy.orm import Session

from app.models import Document, Event, LoginSession, Proposal, StagedFile, utc_now
from app.services.events import restore_limit
from app.services.files import files_folder, remove_stored

ONE_DAY = 24 * 60 * 60


def clean_up(engine: Engine) -> None:
    with Session(engine) as db:
        db.execute(delete(LoginSession).where(LoginSession.expires_at <= utc_now()))
        db.execute(delete(Event).where(Event.deleted_at <= restore_limit()))
        db.execute(delete(StagedFile).where(StagedFile.expires_at <= utc_now()))
        db.execute(
            update(Proposal)
            .where(Proposal.state == "waiting", Proposal.expires_at <= utc_now())
            .values(state="expired")
        )
        db.commit()
        folder = files_folder(db)
        in_use = {
            *db.scalars(select(Document.stored_name)),
            *db.scalars(select(StagedFile.stored_name)),
        }
    remove_unused(folder, in_use)


def remove_unused(folder: Path, in_use: set[str]) -> None:
    """Leaves new files alone, because an upload saves its file before its row."""
    if not folder.is_dir():
        return
    oldest = time.time() - ONE_DAY
    for path in folder.iterdir():
        if path.is_file() and path.name not in in_use and path.stat().st_mtime < oldest:
            remove_stored(path)
