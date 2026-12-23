"""Worker process: builds the renderer from settings and runs Dramatiq workers.

Process wiring only (exercised by the end-to-end run, not by unit tests):
``python -m vidgen.worker``.
"""

from __future__ import annotations

import signal
import threading
from collections.abc import Callable
from functools import partial
from pathlib import Path

import dramatiq
from dramatiq import Worker
from dramatiq.brokers.redis import RedisBroker
from redis import Redis
from sqlalchemy.orm import sessionmaker

import vidgen
from vidgen.api.container import (
    AppDeps,
    build_cipher,
    build_container,
    default_heartbeat,
    default_queue_heartbeats,
    default_schema_reader,
    default_stage_reporter,
)
from vidgen.domain.retry import RetryPolicy
from vidgen.domain.timing import TimingRules
from vidgen.infrastructure.clock import SystemClock
from vidgen.infrastructure.crypto.aesgcm import AesGcmCipher
from vidgen.infrastructure.db.row_store import SqlRowStore
from vidgen.infrastructure.db.schema_reader import SqlSchemaVersionReader
from vidgen.infrastructure.db.uow import SqlUnitOfWork, get_engine, uow_factory
from vidgen.infrastructure.ffmpeg.encoder import FfmpegVideoEncoder
from vidgen.infrastructure.ffmpeg.label import build_label_renderer
from vidgen.infrastructure.local_ai.factory import (
    AiAdapters,
    build_ai_adapters,
    effective_worker_threads,
    log_startup_warning,
    release_models,
    warmable_adapters,
)
from vidgen.infrastructure.modal_ai.factory import build_modal_adapters
from vidgen.infrastructure.provider_registry import load_registry
from vidgen.infrastructure.queue.dramatiq_queue import DramatiqJobQueue
from vidgen.infrastructure.queue.redis_heartbeat import (
    HeartbeatLoop,
    RedisQueueHeartbeats,
    RedisWorkerHeartbeat,
)
from vidgen.infrastructure.queue.redis_leases import RedisRowLeases
from vidgen.infrastructure.storage.local import LocalStorage
from vidgen.logging import configure_logging
from vidgen.ports.progress import StageReporter
from vidgen.ports.rows import PreviewSink
from vidgen.services.provider_guard import ProviderGuard
from vidgen.services.render_row import RenderConfig, RowRenderer
from vidgen.services.requeue import requeue_stuck_rows
from vidgen.services.schema_check import SchemaCheck
from vidgen.services.spelling_filler import SpellingFiller
from vidgen.settings import Settings, get_settings
from vidgen.worker import quality_wiring
from vidgen.worker.actors import WorkerConfig, register_actors
from vidgen.worker.model_memory import build_preview_speller, build_voices_first
from vidgen.worker.periodic import PeriodicTask
from vidgen.worker.quality_wiring import (
    add_quality_gate,
    build_name_check,
    build_quality_checker,
    build_temp_cleanup_job,
)
from vidgen.worker.retention_wiring import build_retention_job
from vidgen.worker.schema_log import report_schema_at_start
from vidgen.worker.warm_up import warm_up_if_enabled

FONT_DIR = Path(vidgen.__file__).parent / "assets" / "fonts"
DEVANAGARI_FONT = "NotoSansDevanagari-Bold.ttf"
LATIN_FONT = "NotoSans-Bold.ttf"
FFMPEG = quality_wiring.FFMPEG
# Per million queue commands: recovers a dead worker's jobs in about 1 minute, not 5.
QUEUE_MAINTENANCE_CHANCE = 100_000


def render_config(settings: Settings) -> RenderConfig:
    """Rendering options from settings."""
    return RenderConfig(
        creator_entity=settings.creator_entity,
        pause_s=settings.pause_seconds,
        label_band_share=settings.label_band_share,
        label_style=settings.label_style,
        name_gap_s=settings.name_gap_s,
        spoken_suffix=settings.spoken_suffix,
        timing=TimingRules(
            max_stretch_ratio=settings.max_stretch_ratio,
            max_extension_s=settings.max_extension_seconds,
            crossfade_ms=settings.crossfade_ms,
        ),
        retry=RetryPolicy(
            timeout_seconds=settings.row_timeout_seconds,
            delay_seconds=settings.retry_delay_seconds,
            max_retries=settings.max_retries,
        ),
    )


def build_renderer(
    settings: Settings,
    sink: PreviewSink,
    stage_reporter: StageReporter | None = None,
    ai: AiAdapters | None = None,
) -> RowRenderer:
    """The row renderer; AI adapters follow ``ai_mode`` (fake or local), the engine is real."""
    if settings.ai_backend != "fake":
        raise RuntimeError("Real AI adapters arrive in M2; set VIDGEN_AI_MODE=local instead.")
    ai = ai or (
        build_modal_adapters(settings)
        if settings.ai_mode == "modal"
        else build_ai_adapters(settings)
    )
    factory = sessionmaker(get_engine(settings.database_url), expire_on_commit=False)
    cipher = AesGcmCipher(
        keys={settings.encryption_key_id: settings.encryption_key_bytes()},
        active_key_id=settings.encryption_key_id,
        index_key=settings.index_key_bytes(),
    )
    storage = LocalStorage(settings.storage_root)
    return RowRenderer(
        row_store_factory=lambda: SqlRowStore(factory, cipher),
        storage=storage,
        speech=build_voices_first(settings, ai, storage, SqlRowStore(factory, cipher)),
        voice=ai.voice,
        lipsync=ai.lipsync,
        lipsync_high=getattr(ai, "lipsync_high", None),
        encoder=FfmpegVideoEncoder(
            ffmpeg_path=FFMPEG,
            timeout_seconds=settings.row_timeout_seconds,
            crossfade_ms=settings.crossfade_ms,
        ),
        quality=add_quality_gate(settings, build_quality_checker(settings)),
        name_check=build_name_check(settings, ai.stt),
        labels=build_label_renderer(
            settings.label_style,
            devanagari_font=FONT_DIR / DEVANAGARI_FONT,
            latin_font=FONT_DIR / LATIN_FONT,
        ),
        clock=SystemClock(),
        config=render_config(settings),
        preview_sink=sink,
        preview_speller=build_preview_speller(settings, ai, SqlRowStore(factory, cipher)),
        stage_reporter=stage_reporter,
        leases=RedisRowLeases(Redis.from_url(settings.redis_url)),
        provider_guard=ProviderGuard(
            load_registry(
                settings.providers_file,
                ai_mode=settings.ai_mode,
                queue_name=settings.queue_name,
                modal_spend_cap_usd=settings.modal_spend_cap_usd,
                modal_rate_per_second=settings.modal_rate_per_second,
            ),
            row_timeout_seconds=settings.row_timeout_seconds,
        ),
    )


def build_spelling_filler(
    settings: Settings, ai: AiAdapters | None = None
) -> SpellingFiller | None:  # pragma: no cover
    """The spelling job (BL-11); only local mode has a transliterator to run it."""
    if settings.ai_mode != "local":
        return None
    cipher = AesGcmCipher(
        keys={settings.encryption_key_id: settings.encryption_key_bytes()},
        active_key_id=settings.encryption_key_id,
        index_key=settings.index_key_bytes(),
    )
    factory = sessionmaker(get_engine(settings.database_url), expire_on_commit=False)
    return SpellingFiller(
        SqlRowStore(factory, cipher),
        (ai or build_ai_adapters(settings)).transliterator,
        make_room=None if ai is None else partial(release_models, ai.voice, ai.lipsync),
    )


def build_requeue_job(
    settings: Settings, broker: RedisBroker
) -> Callable[[], object]:  # pragma: no cover
    """The lost-message recovery pass, ready to run on a timer."""
    cipher = build_cipher(settings)
    factory = uow_factory(settings.database_url)
    queue = DramatiqJobQueue(broker, queue_name=settings.queue_name)
    clock = SystemClock()
    registry = load_registry(
        settings.providers_file,
        ai_mode=settings.ai_mode,
        queue_name=settings.queue_name,
        modal_spend_cap_usd=settings.modal_spend_cap_usd,
        modal_rate_per_second=settings.modal_rate_per_second,
    )

    def job() -> object:
        return requeue_stuck_rows(
            lambda: SqlUnitOfWork(factory, cipher),
            queue,
            clock,
            stuck_after_seconds=settings.stuck_after_seconds,
            provider_queues={p.id: p.queue for p in registry.providers},
        )

    return job


def build_periodic_tasks(
    settings: Settings,
    broker: RedisBroker,
    *,
    requeue_job: Callable[[], object] | None = None,
    cleanup_job: Callable[[], object] | None = None,
    retention_job: Callable[[], object] | None = None,
) -> list[PeriodicTask]:
    """The worker's timers in start order: requeue, temp cleanup, retention (jobs injectable)."""
    return [
        PeriodicTask(
            requeue_job or build_requeue_job(settings, broker), settings.requeue_interval_seconds
        ),
        PeriodicTask(
            cleanup_job or build_temp_cleanup_job(settings), settings.temp_cleanup_interval_seconds
        ),
        PeriodicTask(
            retention_job or build_retention_job(settings), settings.retention_interval_seconds
        ),
    ]


class QueueBeat:
    """One beat renews the legacy shared key and this worker's own queue key (AC2)."""

    def __init__(
        self, legacy: RedisWorkerHeartbeat, queues: RedisQueueHeartbeats, queue: str
    ) -> None:
        self._legacy, self._queues, self._queue = legacy, queues, queue

    def beat(self) -> None:
        """Renew both keys."""
        self._legacy.beat()
        self._queues.beat(self._queue)


def run() -> None:  # pragma: no cover
    """Start the worker threads and wait for SIGINT or SIGTERM."""
    settings = get_settings()
    configure_logging()
    report_schema_at_start(
        SchemaCheck(
            SqlSchemaVersionReader(get_engine(settings.database_url)),
            SystemClock(),
            settings.schema_check_ttl_seconds,
        )
    )
    log_startup_warning(settings)
    if settings.ai_mode == "local":
        warm_up_if_enabled(settings, warmable_adapters(build_ai_adapters(settings)))
    broker = RedisBroker(  # type: ignore[no-untyped-call]
        url=settings.redis_url, maintenance_chance=QUEUE_MAINTENANCE_CHANCE
    )
    dramatiq.set_broker(broker)
    sink = build_container(settings, AppDeps(schema_reader=default_schema_reader(settings))).batches
    ai = build_ai_adapters(settings) if settings.ai_mode == "local" else None  # shared models
    renderer = build_renderer(settings, sink, default_stage_reporter(settings), ai)
    register_actors(
        broker,
        renderer,
        WorkerConfig.from_settings(settings),
        spelling_filler=build_spelling_filler(settings, ai),
    )
    queue = settings.queue_name
    worker = Worker(broker, worker_threads=effective_worker_threads(settings))
    stop = threading.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_: stop.set())
    beat = HeartbeatLoop(
        QueueBeat(default_heartbeat(settings), default_queue_heartbeats(settings), queue),
        settings.heartbeat_interval_seconds,
    )
    worker.start()
    beat.start()
    tasks = build_periodic_tasks(settings, broker)
    for task in tasks:
        task.start()
    try:
        stop.wait()
    finally:
        for task in reversed(tasks):
            task.stop()
        beat.stop()
        worker.stop()
