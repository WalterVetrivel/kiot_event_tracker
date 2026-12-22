"""Keeps only the sources that the tools returned, while the answer is still being written."""

import re
from typing import Any

# [2], [2, 5] or 【2†source】, which is how some models write it.
MARK = re.compile(r" *(?:\[(\d+(?:\s*[,;]\s*\d+)*)\]|【(\d+)[^】]{0,40}】)")
UNFINISHED = re.compile(r"(\[[\d\s,;]*|【[^】]{0,45})$")
LONGEST = 60


class Citations:
    def __init__(self, sources: list[dict[str, Any]]) -> None:
        self.sources = sources  # The tools add to this list while the model works.
        self.used: list[int] = []
        self.held = ""

    def add(self, text: str) -> str:
        """Returns what can be shown now. A mark that is only half written is held back."""
        text = self.held + text
        cut = UNFINISHED.search(text)
        start = cut.start() if cut and len(text) - cut.start() < LONGEST else len(text)
        # A space may turn out to come before a mark that is removed.
        while start and text[start - 1] == " ":
            start -= 1
        self.held = text[start:]
        return self.checked(text[:start])

    def finish(self) -> str:
        text, self.held = self.held, ""
        return self.checked(text)

    def checked(self, text: str) -> str:
        return MARK.sub(self.renumber, text)

    def renumber(self, found: re.Match) -> str:
        numbers = [int(n) for n in re.findall(r"\d+", found[1] or found[2])]
        known = [n for n in dict.fromkeys(numbers) if 1 <= n <= len(self.sources)]
        for number in known:
            if number not in self.used:
                self.used.append(number)
        marks = "".join(f"[{self.used.index(n) + 1}]" for n in known)
        return f" {marks}" if marks and found[0].startswith(" ") else marks

    def cited(self) -> list[dict[str, Any]]:
        """In the order they appear, numbered from 1 as in the answer."""
        return [
            {"n": position, **self.sources[number - 1]}
            for position, number in enumerate(self.used, start=1)
        ]
