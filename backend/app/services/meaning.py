"""Search by meaning: turns text into 384 numbers that are close for similar meanings.

The model runs on the laptop. It is downloaded once, about 70 MB, and kept in the data folder.
Windows may block its libraries and the first download needs internet, so everything here can
be unavailable. Search then goes by words alone.
"""

import logging
import os
import threading
import time
from pathlib import Path

LOG = logging.getLogger("uvicorn.error")
MODEL = "BAAI/bge-small-en-v1.5"
RETRY_AFTER = 15 * 60


class MeaningModel:
    def __init__(self) -> None:
        self.model = None
        self.next_try = 0.0
        self.loading = threading.Lock()

    @property
    def ready(self) -> bool:
        return self.model is not None

    def load_soon(self, folder: Path) -> None:
        """Loads in a thread of its own, so a slow download holds nothing up."""
        if not self.ready and not self.loading.locked() and time.monotonic() >= self.next_try:
            threading.Thread(target=self.load, args=[folder], daemon=True).start()

    def load(self, folder: Path) -> bool:
        with self.loading:
            if self.ready:
                return True
            try:
                os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
                os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
                from fastembed import TextEmbedding
                from loguru import logger

                logger.disable("fastembed")  # The warning below says it in plain words.
                self.model = TextEmbedding(MODEL, cache_dir=str(folder), threads=2)
            except Exception as error:  # A blocked library, no internet or a damaged download
                self.next_try = time.monotonic() + RETRY_AFTER
                LOG.warning(
                    "Search by meaning is off, so files are searched by words only."
                    " It will be tried again in 15 minutes. (%s: %s)",
                    type(error).__name__,
                    str(error).splitlines()[0][:200] if str(error) else "",
                )
                return False
            return True

    def of_passages(self, texts: list[str]) -> list[bytes]:
        return [vector.astype("float32").tobytes() for vector in self.model.embed(texts)]

    def closest(self, question: str, passages: list[tuple[int, bytes]], count: int) -> list[int]:
        """The ids of the passages closest in meaning to the question, best first."""
        import numpy

        if not passages:
            return []
        wanted = numpy.asarray(next(iter(self.model.query_embed(question))), dtype="float32")
        table = numpy.frombuffer(b"".join(numbers for _, numbers in passages), dtype="float32")
        scores = table.reshape(len(passages), -1) @ wanted
        return [passages[i][0] for i in numpy.argsort(-scores, kind="stable")[:count]]


meaning = MeaningModel()
