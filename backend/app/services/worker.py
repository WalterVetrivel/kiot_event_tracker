"""Work that happens in the background while the app runs."""

import logging
import threading
import time

from sqlalchemy import Engine

from app.services import cleanup, reading

LOG = logging.getLogger("uvicorn.error")
ONE_DAY = 24 * 60 * 60


class Worker:
    """One thread, so files are read in order and the laptop stays responsive."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.wake = threading.Event()
        self.stopping = False
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        self.stopping = False
        self.thread = threading.Thread(target=self.run, name="worker", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        """Does not wait for a long scan. The next start reads that file again."""
        self.stopping = True
        self.wake.set()
        if self.thread:
            self.thread.join(timeout=2)

    def run(self) -> None:
        next_cleanup = 0.0
        self.attempt(reading.requeue_unfinished)
        while not self.stopping:
            if time.monotonic() >= next_cleanup:
                self.attempt(cleanup.clean_up)
                next_cleanup = time.monotonic() + ONE_DAY
            self.wake.clear()
            if not self.attempt(reading.read_next):
                # The demo reset adds files from another process, so also look now and then.
                self.wake.wait(timeout=5)

    def attempt(self, work) -> object:
        try:
            return work(self.engine)
        except Exception:
            LOG.exception("Background work failed and will be tried again")
            return None
