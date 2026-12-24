"""FastAPI application factory (thin HTTP layer)."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from vidgen.api import (
    routes_audit,
    routes_auth,
    routes_batch_edits,
    routes_batch_files,
    routes_batch_voices,
    routes_batches,
    routes_providers,
    routes_system,
    routes_templates,
    routes_videos,
)
from vidgen.api.container import AppDeps, build_container
from vidgen.api.errors import install_error_handlers
from vidgen.api.schema_gate import install_schema_gate
from vidgen.settings import Settings

# Loggers of HTTP client libraries; they log full request URLs at INFO (see create_app).
HTTP_CLIENT_LOGGERS: tuple[str, ...] = ("httpx", "httpx2")


def create_app(settings: Settings, *, deps: AppDeps | None = None) -> FastAPI:
    """Build the app from explicit settings; ``deps`` replaces adapters (tests)."""
    # HTTP client libraries log full URLs, and URLs can carry search text (personal data, C5).
    for name in HTTP_CLIENT_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
    app = FastAPI(title="Dynamic Video Generator", docs_url=None, redoc_url=None)
    app.state.container = build_container(settings, deps or AppDeps())
    install_error_handlers(app)
    install_schema_gate(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        """Liveness probe; open to everyone."""
        return {"status": "ok"}

    for router in (
        routes_auth.open_router,
        routes_auth.protected_router,
        routes_templates.router,
        routes_audit.router,
        routes_system.router,
        routes_batches.router,
        routes_providers.router,
        routes_batch_edits.router,
        routes_batch_files.router,
        routes_batch_voices.router,
        routes_videos.router,
        routes_batches.stats_router,
    ):
        # Mounted flat (not via include_router) so ``app.routes`` lists every endpoint and the
        # "every route needs a session" test can walk it.
        app.router.routes.extend(router.routes)
    return app
