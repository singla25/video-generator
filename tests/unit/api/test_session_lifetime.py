"""Session cookie lifetime (round 4, finding 3; Admin chose to shorten it to about two hours)."""

from __future__ import annotations

from pathlib import Path

from tests.integration.api.conftest import make_settings
from tests.unit.meta.conftest import ROOT

URL = "postgresql+psycopg://vidgen:devpassword@127.0.0.1:5432/vidgen_unit_nodb_test"
SESSION_MINUTES = 120
ADR = ROOT / "docs" / "decisions" / "ADR-006-admin-auth.md"


def test_default_session_lifetime_is_two_hours(tmp_path: Path) -> None:
    """A copied cookie stays valid for at most this long (was 480 minutes)."""
    assert make_settings(URL, tmp_path).session_ttl_minutes == SESSION_MINUTES


def test_the_lifetime_can_still_be_set(tmp_path: Path) -> None:
    """The setting stays an override for operators."""
    assert make_settings(URL, tmp_path, session_ttl_minutes=30).session_ttl_minutes == 30


def test_the_auth_decision_records_that_logout_does_not_revoke_a_copied_cookie() -> None:
    """The limit of the stateless session cookie is written down next to its design."""
    text = ADR.read_text(encoding="utf-8").lower()
    assert "logout" in text
    assert "does not revoke" in text
    assert "session_version" in text
