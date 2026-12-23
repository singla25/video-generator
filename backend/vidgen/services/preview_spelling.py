"""Spells the preview row in the worker, before the preview is rendered.

The web server used to do this while answering a poll. That loaded a second large model next to
the worker's voice and lip sync models, more than a 24 GB Mac holds, and the page hung while it
loaded. The spelling is a suggestion only: the human still confirms it.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace

from vidgen.ports import Transliterator
from vidgen.ports.rows import RowJob, SpellingStore

logger = logging.getLogger(__name__)


class PreviewSpeller:
    """Gives a preview job its spoken name; a failure leaves the job as it was."""

    def __init__(
        self,
        store: SpellingStore,
        transliterator: Transliterator,
        script: str,
        make_room: Callable[[], None] | None = None,
    ) -> None:
        self._store = store
        self._translit = transliterator
        self._script = script
        self._make_room = make_room  # for a transliterator that always loads a model

    def __call__(self, job: RowJob) -> RowJob:
        """The job with a stored spelling; the model is unloaded again before rendering."""
        if job.spoken_name:
            return job
        try:
            if self._make_room is not None:
                self._make_room()
            spoken = self._translit.transliterate(job.name, self._script).strip()
            if spoken and self._store.set_spoken_name(job.row_id, spoken):
                return replace(job, spoken_name=spoken)
        except Exception as exc:  # no suggestion is better than no preview; never log the name
            logger.warning("preview spelling failed", extra={"error_type": type(exc).__name__})
        finally:
            release = getattr(self._translit, "release", None)
            if callable(release):
                release()
        return job
