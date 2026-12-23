"""A spelling model that is only in memory while it is answering.

The web server asks for the preview row's spelling on every poll. Keeping the model loaded took
several GB from the worker on a 24 GB Mac, so answers are remembered and the model is released.
"""

from __future__ import annotations

import threading
from collections import OrderedDict

from vidgen.ports import Transliterator

KEEP_ANSWERS = 128


class ReleasingTransliterator:
    """``Transliterator`` port: remember answers, unload the model after each new one."""

    def __init__(self, inner: Transliterator, keep: int = KEEP_ANSWERS) -> None:
        self._inner = inner
        self._keep = keep
        self._answers: OrderedDict[tuple[str, str], str] = OrderedDict()
        self._lock = threading.Lock()

    def transliterate(self, text: str, target_script: str) -> str:
        """The spelling of ``text``; held in memory only, never logged."""
        key = (text, target_script)
        with self._lock:  # two polls must not load or release the model under each other
            if key in self._answers:
                return self._answers[key]
            try:
                answer = self._inner.transliterate(text, target_script)
            finally:
                self._release()
            self._answers[key] = answer
            if len(self._answers) > self._keep:
                self._answers.popitem(last=False)
            return answer

    def _release(self) -> None:
        release = getattr(self._inner, "release", None)
        if callable(release):
            release()
