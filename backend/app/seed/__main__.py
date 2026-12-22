"""`python -m app.seed --reset` puts the demo back to its starting data."""

import argparse

from app.config import get_settings
from app.db import make_engine, update_tables
from app.seed import back_up_database, reset

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m app.seed")
    parser.add_argument(
        "--reset",
        action="store_true",
        required=True,
        help="back up the database, then replace everything in it with the sample data",
    )
    parser.parse_args()

    data_dir = get_settings().data_dir
    backup = back_up_database(data_dir)
    if backup:
        print(f"Saved a backup to {backup}")
    engine = make_engine(data_dir)
    update_tables(engine)
    reset(engine)
    print("The demo is back to its starting data.")
