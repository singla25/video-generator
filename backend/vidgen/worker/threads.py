"""Starting the Dramatiq worker threads from code."""

from __future__ import annotations

from dramatiq import Broker, Worker


def start_worker(broker: Broker, *, worker_threads: int) -> Worker:
    """Start the worker threads with the time limit switched on.

    The limit's timer starts on ``process_boot``, which only Dramatiq's command line emits, so a
    worker started from code has to emit it itself. Call this from the main thread.
    """
    broker.emit_after("process_boot")
    worker = Worker(broker, worker_threads=worker_threads)
    worker.start()
    return worker
