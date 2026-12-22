"""Opens the SQLite database and keeps its tables up to date."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATABASE_NAME = "kiot.db"


def make_engine(data_dir: Path) -> Engine:
    data_dir.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{(data_dir / DATABASE_NAME).as_posix()}")

    @event.listens_for(engine, "connect")
    def set_up_connection(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA busy_timeout = 5000")

    return engine


def update_tables(engine: Engine) -> None:
    config = Config()
    config.set_main_option("script_location", (BACKEND_DIR / "migrations").as_posix())
    config.attributes["engine"] = engine
    command.upgrade(config, "head")
