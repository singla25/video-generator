"""Every way of starting the API leaves the caller's address alone.

uvicorn rewrites the client address from ``X-Forwarded-For`` for local callers by default, which
let one caller dodge the wrong-password lock by sending a new address each time. The app has its
own ``trusted_proxies`` rule for that header.
"""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("path", "flag"),
    [
        ("scripts/dev_up.sh", "--no-proxy-headers"),
        ("Dockerfile.backend", '"--no-proxy-headers"'),
        ("tests/frontend/e2e/serve_api.py", "proxy_headers=False"),
    ],
)
def test_the_server_is_started_without_proxy_headers(path: str, flag: str) -> None:
    assert flag in (ROOT / path).read_text(encoding="utf-8")
