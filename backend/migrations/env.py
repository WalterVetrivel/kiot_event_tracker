from alembic import context

from app.config import get_settings
from app.db import make_engine
from app.models import Base

config = context.config

# The app passes its own database. The alembic command uses the one in .env.
engine = config.attributes.get("engine") or make_engine(get_settings().data_dir)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
