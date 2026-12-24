"""Wires settings, adapters and services into one object held by the app."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import timedelta

import redis
from argon2 import PasswordHasher
from dramatiq.brokers.redis import RedisBroker

from vidgen.api.client_address import Network, parse_networks
from vidgen.api.security import SessionCodec
from vidgen.infrastructure.clock import SystemClock
from vidgen.infrastructure.consent import detect_consent_type
from vidgen.infrastructure.crypto.aesgcm import AesGcmCipher
from vidgen.infrastructure.db.login_state import SqlLoginStateStore
from vidgen.infrastructure.db.schema_reader import SqlSchemaVersionReader
from vidgen.infrastructure.db.uow import SqlUnitOfWork, get_engine, uow_factory
from vidgen.infrastructure.fakes import FakeSpeechToText
from vidgen.infrastructure.ffmpeg.probe import FfprobeVideoProbe
from vidgen.infrastructure.local_ai.factory import build_ai_adapters
from vidgen.infrastructure.local_ai.releasing import ReleasingTransliterator
from vidgen.infrastructure.modal_ai.factory import build_modal_adapters
from vidgen.infrastructure.provider_registry import load_registry
from vidgen.infrastructure.queue.dramatiq_queue import DramatiqJobQueue
from vidgen.infrastructure.queue.redis_heartbeat import RedisQueueHeartbeats, RedisWorkerHeartbeat
from vidgen.infrastructure.queue.redis_progress import RedisStageReporter
from vidgen.infrastructure.sheets.reader import FileSheetReader
from vidgen.infrastructure.storage.local import LocalStorage
from vidgen.ports import (
    Clock,
    JobQueue,
    SpeechToText,
    Storage,
    VideoLimits,
    VideoProbe,
    WorkerHeartbeat,
)
from vidgen.ports.models import TemplateRecord
from vidgen.ports.progress import StageReporter
from vidgen.ports.providers import QueueHeartbeats
from vidgen.ports.schema import SchemaVersionReader
from vidgen.services.audit import AuditTrail
from vidgen.services.batch_support import BatchContext
from vidgen.services.batches import BatchService
from vidgen.services.login_guard import LoginGuard, LoginRules
from vidgen.services.login_memory import InMemoryLoginStateStore
from vidgen.services.schema_check import SchemaCheck
from vidgen.services.templates import TemplateService
from vidgen.services.video_library import VideoLibrary
from vidgen.settings import Settings


@dataclass
class AppDeps:
    """Optional replacements for the real adapters (used by tests; ``None`` = real)."""

    clock: Clock | None = None
    speech_to_text: SpeechToText | None = None
    video_probe: VideoProbe | None = None
    storage: Storage | None = None
    job_queue: JobQueue | None = None
    worker_heartbeat: WorkerHeartbeat | None = None
    stage_reporter: StageReporter | None = None
    queue_heartbeats: QueueHeartbeats | None = None
    schema_reader: SchemaVersionReader | None = None


class _NotConfiguredSpeechToText:
    """Placeholder until the fake/real STT adapters exist (T14 / M2); analysis then fails."""

    def transcribe(self, audio: object, hint: str | None = None) -> list[object]:
        raise RuntimeError("speech-to-text is not configured")


@dataclass
class Container:
    """Everything the request handlers need."""

    settings: Settings
    clock: Clock
    codec: SessionCodec
    guard: LoginGuard
    memory_guard: LoginGuard  # same rules, in memory: only while the database has no tables
    hasher: PasswordHasher
    trusted_proxies: tuple[Network, ...]
    audit: AuditTrail
    templates: TemplateService
    batches: BatchService
    videos: VideoLibrary
    storage: Storage
    queue: JobQueue
    heartbeat: WorkerHeartbeat
    schema: SchemaCheck | None  # None = gate off (no reader supplied)


def _default_stt(settings: Settings) -> SpeechToText:
    """Whisper in local mode, else the fake transcriber."""
    if settings.ai_mode == "local":
        return build_ai_adapters(settings).stt
    if settings.ai_mode == "modal":
        return build_modal_adapters(settings).stt
    if settings.ai_backend == "fake":
        return FakeSpeechToText()
    return _NotConfiguredSpeechToText()  # type: ignore[return-value]


def build_cipher(settings: Settings) -> AesGcmCipher:
    """The field cipher from the configured keys (shared by the API and the worker)."""
    return AesGcmCipher(
        keys={settings.encryption_key_id: settings.encryption_key_bytes()},
        active_key_id=settings.encryption_key_id,
        index_key=settings.index_key_bytes(),
    )


def default_queue(settings: Settings) -> JobQueue:
    """The Dramatiq queue on the configured Redis (the connection opens on first use)."""
    broker = RedisBroker(url=settings.redis_url)  # type: ignore[no-untyped-call]
    return DramatiqJobQueue(broker, queue_name=settings.queue_name)


def default_heartbeat(settings: Settings) -> RedisWorkerHeartbeat:
    """The Redis heartbeat on the configured Redis (the connection opens on first use)."""
    return RedisWorkerHeartbeat(
        redis.Redis.from_url(settings.redis_url),
        key=settings.heartbeat_key,
        ttl_seconds=settings.heartbeat_ttl_seconds,
    )


def default_queue_heartbeats(settings: Settings) -> RedisQueueHeartbeats:
    """Per-queue worker heartbeats on the configured Redis (the connection opens on first use)."""
    return RedisQueueHeartbeats(
        redis.Redis.from_url(settings.redis_url), ttl_seconds=settings.heartbeat_ttl_seconds
    )


def default_stage_reporter(settings: Settings) -> RedisStageReporter:
    """The preview stage store on the configured Redis (the connection opens on first use)."""
    return RedisStageReporter(redis.Redis.from_url(settings.redis_url))


def default_schema_reader(settings: Settings) -> SqlSchemaVersionReader:
    """The real read-only schema reader on the configured database (production wiring)."""
    return SqlSchemaVersionReader(get_engine(settings.database_url))


def _schema_check(settings: Settings, deps: AppDeps, clock: Clock) -> SchemaCheck | None:
    """The cached schema check, or None (gate off) when no reader was supplied."""
    if deps.schema_reader is None:
        return None
    return SchemaCheck(deps.schema_reader, clock, settings.schema_check_ttl_seconds)


def build_container(settings: Settings, deps: AppDeps) -> Container:
    """Create the container; refuses to start without an admin password hash."""
    if not settings.admin_password_hash.get_secret_value().strip():
        raise ValueError("admin password hash is not set")
    clock = deps.clock or SystemClock()
    factory = uow_factory(settings.database_url)
    get_engine(settings.database_url)

    cipher = build_cipher(settings)

    def open_uow() -> SqlUnitOfWork:
        return SqlUnitOfWork(factory, cipher)

    storage = deps.storage or LocalStorage(settings.storage_root)

    limits = VideoLimits(
        settings.max_video_bytes, settings.max_video_seconds, settings.min_video_seconds
    )
    templates = TemplateService(
        uow=open_uow,
        storage=storage,
        probe=deps.video_probe or FfprobeVideoProbe(limits),
        stt=deps.speech_to_text or _default_stt(settings),
        clock=clock,
        confidence_threshold=settings.stt_confidence_threshold,
        name_match_threshold=settings.name_match_threshold,
        spoken_suffix=settings.spoken_suffix,
        sniff_consent=detect_consent_type,
    )
    rules = LoginRules(
        max_failures=settings.login_max_failures,
        max_failures_global=settings.login_max_failures_global,
        window=timedelta(minutes=settings.login_window_minutes),
        lockout=timedelta(minutes=settings.login_lockout_minutes),
        throttle_gap=timedelta(seconds=settings.login_throttle_seconds),
    )
    queue = deps.job_queue or default_queue(settings)
    ai = (
        build_modal_adapters(settings)
        if settings.ai_mode == "modal"
        else build_ai_adapters(settings)
    )
    registry = load_registry(
        settings.providers_file,
        ai_mode=settings.ai_mode,
        queue_name=settings.queue_name,
        modal_spend_cap_usd=settings.modal_spend_cap_usd,
        modal_rate_per_second=settings.modal_rate_per_second,
    )
    batch_context = BatchContext(
        uow=open_uow,
        storage=storage,
        clock=clock,
        queue=queue,
        reader=FileSheetReader(),
        max_sheet_rows=settings.max_sheet_rows,
        max_name_graphemes=settings.max_name_graphemes,
        retention_days=settings.retention_days,
        transliterator=ReleasingTransliterator(ai.transliterator),
        require_spelling=settings.ai_mode == "local",
        spoken_suffix=settings.spoken_suffix,
        voice_preview=settings.ai_mode != "modal",
        stage_reporter=deps.stage_reporter or default_stage_reporter(settings),
        providers=registry,
        queue_heartbeats=deps.queue_heartbeats or default_queue_heartbeats(settings),
        provider_env=os.environ,  # live view: requires_env is read at request time
        row_timeout_seconds=settings.row_timeout_seconds,
    )
    batches = BatchService(batch_context)
    return Container(
        settings=settings,
        clock=clock,
        codec=SessionCodec(
            settings.session_secret.get_secret_value(),
            settings.session_version,
            timedelta(minutes=settings.session_ttl_minutes),
        ),
        guard=LoginGuard(rules, SqlLoginStateStore(factory)),
        memory_guard=LoginGuard(rules, InMemoryLoginStateStore()),
        hasher=PasswordHasher(),
        trusted_proxies=parse_networks(settings.trusted_proxies),
        audit=AuditTrail(open_uow, clock),
        templates=templates,
        batches=batches,
        videos=VideoLibrary(batch_context),
        storage=storage,
        queue=queue,
        heartbeat=deps.worker_heartbeat or default_heartbeat(settings),
        schema=_schema_check(settings, deps, clock),
    )


__all__ = ["AppDeps", "Container", "TemplateRecord", "build_container", "default_schema_reader"]
