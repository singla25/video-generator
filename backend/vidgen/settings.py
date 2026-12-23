"""Application settings, read from ``VIDGEN_*`` environment variables."""

from __future__ import annotations

from functools import lru_cache
from ipaddress import ip_network
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_MODAL_SPEND_CAP_USD = 5.0  # the Admin's limit
DEFAULT_MODAL_RATE_PER_SECOND = 0.0006  # placeholder until the spike measures the real cost


class Settings(BaseSettings):
    """All configurable values. Secrets have no defaults and must be provided."""

    model_config = SettingsConfigDict(env_prefix="VIDGEN_", extra="ignore")

    # Required, no defaults. The Admin supplies the real creator entity name (D13/C3).
    creator_entity: str

    # Secrets (no defaults)
    encryption_key: SecretStr
    index_key: SecretStr
    session_secret: SecretStr
    admin_password_hash: SecretStr

    # Infrastructure
    database_url: str = "postgresql+psycopg://vidgen:devpassword@127.0.0.1:5432/vidgen"
    redis_url: str = "redis://127.0.0.1:6379/0"
    storage_root: Path = Path("./media")
    ai_backend: Literal["fake", "real"] = "fake"  # legacy M1 switch; superseded by ai_mode
    ai_mode: Literal["fake", "local", "modal"] = "fake"
    modal_app_name: str = Field(default="vidgen-ai", min_length=1)
    # Placeholders until the Admin's spike measures the real cost. The cap is the Admin's $5 limit.
    modal_spend_cap_usd: float = Field(default=DEFAULT_MODAL_SPEND_CAP_USD, gt=0)
    modal_rate_per_second: float = Field(default=DEFAULT_MODAL_RATE_PER_SECOND, gt=0)
    local_ai_weights_dir: Path = Path("./models")
    whisper_size: Literal["small", "medium"] = "small"  # local speech-to-text model size
    latentsync_dir: Path | None = None  # LatentSync home folder; offers the "high" lip sync
    modal_whisper_size: Literal["small", "medium"] = "medium"  # GPU app model size

    # Upload limits
    max_video_bytes: int = Field(default=500 * 1024 * 1024, gt=0)
    max_video_seconds: float = Field(default=300.0, gt=0)
    min_video_seconds: float = Field(default=1.0, gt=0)
    max_sheet_bytes: int = Field(default=50 * 1024 * 1024, gt=0)
    max_sheet_rows: int = Field(default=100_000, gt=0)
    max_consent_bytes: int = Field(default=10 * 1024 * 1024, gt=0)

    # Row validation
    max_name_graphemes: int = Field(default=40, gt=0)

    # Audio timing
    crossfade_ms: int = Field(default=30, ge=20, le=50)
    max_stretch_ratio: float = Field(default=0.15, gt=0, lt=1)
    max_extension_seconds: float = Field(default=1.5, ge=0)
    duration_tolerance_ms: int = Field(default=50, ge=0)
    loudness_tolerance_lu: float = Field(default=1.0, gt=0)
    # for name stretches under 3 s; never stricter than loudness_tolerance_lu
    loudness_tolerance_short_lu: float = Field(default=6.0, gt=0)
    stt_confidence_threshold: float = Field(default=0.6, ge=0, le=1)
    # How alike a heard word and the typed name must sound to count as the name (0 to 1).
    name_match_threshold: float = Field(default=0.8, ge=0, le=1)

    # Queue behaviour
    row_timeout_seconds: int = Field(default=600, gt=0)
    retry_delay_seconds: int = Field(default=10, ge=0)
    max_retries: int = Field(default=1, ge=0)

    # Worker
    label_style: Literal["none", "bubble", "band"] = "none"  # DD-32, DD-60
    label_band_share: float = Field(default=0.10, ge=0.10, le=0.5)  # C2: at least 10 %
    queue_name: str = Field(default="vidgen", min_length=1)
    providers_file: Path | None = None  # TOML registry of render providers; none = one default
    pause_poll_seconds: int = Field(default=5, gt=0)
    worker_threads: int = Field(default=2, gt=0)
    schema_check_ttl_seconds: int = Field(default=5, ge=1, le=300)  # BL-8: cache of the check
    heartbeat_key: str = Field(default="vidgen:worker:heartbeat", min_length=1)
    heartbeat_ttl_seconds: int = Field(default=15, gt=0)
    heartbeat_interval_seconds: float = Field(default=5.0, gt=0)
    stuck_after_seconds: int = Field(default=600, gt=0)  # QUEUED this long = message likely lost
    requeue_interval_seconds: float = Field(default=300.0, gt=0)
    temp_cleanup_interval_seconds: float = Field(default=3600.0, gt=0)  # BL-14
    retention_interval_seconds: float = Field(default=3600.0, gt=0)  # C-10: how often to purge
    # BL-14: .tmp-* files older than this go; a day, so a long render never loses its temp files
    temp_max_age_seconds: float = Field(default=86400.0, gt=0)
    # BL-14: log_only logs output-check issue codes instead of failing the row
    output_check_mode: Literal["enforce", "log_only"] = "enforce"
    # Quality gate (C-31): only logs what it notices; there is no enforcing mode yet
    quality_gate_mode: Literal["off", "log_only"] = "log_only"
    # Listens for the new name with Whisper. Off until its memory cost is measured on the Mac
    quality_gate_name_check: bool = False
    pause_seconds: float = Field(default=0.5, ge=0)  # DD-7: pause after the name, until measured
    # DD-34: extra silence and held frame after the new name
    name_gap_s: float = Field(default=0.25, ge=0, le=1.0)
    # DD-39: honorific spoken after the name; empty switches it off
    spoken_suffix: str = Field(default="जी", max_length=20)
    # Local mode: how often each name is spoken; Whisper picks the clearest. 1 switches it off
    voice_takes: int = Field(default=3, ge=1, le=5)

    # Local models: load each once at worker start, then release it (off: nothing stays in memory)
    warm_up_on_start: bool = False
    voices_first: bool = False  # local mode: speak a batch's names before lip syncing them

    # Retention
    retention_days: int = Field(default=30, gt=0)

    # Auth and sessions (ADR-006, D-15)
    cookie_secure: bool = True
    session_ttl_minutes: int = Field(default=120, gt=0)
    session_version: int = Field(default=1, ge=1)
    login_max_failures: int = Field(default=5, gt=0)
    login_max_failures_global: int = Field(default=50, gt=0)
    login_window_minutes: int = Field(default=15, gt=0)
    login_lockout_minutes: int = Field(default=15, gt=0)
    login_throttle_seconds: int = Field(default=5, gt=0)
    trusted_proxies: list[str] = Field(default_factory=list)

    # Key identity written next to every encrypted value (ADR-005)
    encryption_key_id: str = Field(default="k1", min_length=1, max_length=64)

    @field_validator("creator_entity")
    @classmethod
    def _creator_entity_not_blank(cls, value: str) -> str:
        """Reject an empty or whitespace-only creator entity."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("creator_entity must not be empty")
        return stripped

    @field_validator("trusted_proxies")
    @classmethod
    def _trusted_proxies_are_networks(cls, values: list[str]) -> list[str]:
        """Each entry must be an IP address or CIDR network."""
        for value in values:
            ip_network(value, strict=False)  # raises ValueError with a clear message
        return values

    @model_validator(mode="after")
    def _check_duration_limits(self) -> Settings:
        """Ensure the minimum video length is below the maximum."""
        if self.min_video_seconds >= self.max_video_seconds:
            raise ValueError("min_video_seconds must be below max_video_seconds")
        return self

    @property
    def lipsync_high_available(self) -> bool:
        """Whether a batch may ask for the higher-quality lip sync."""
        return self.ai_mode == "local" and self.latentsync_dir is not None

    def encryption_key_bytes(self) -> bytes:
        """The AES-256 key decoded from its hex setting."""
        return bytes.fromhex(self.encryption_key.get_secret_value())

    def index_key_bytes(self) -> bytes:
        """The blind-index key decoded from its hex setting."""
        return bytes.fromhex(self.index_key.get_secret_value())


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings; fails fast if a secret is missing."""
    return Settings()  # type: ignore[call-arg]
