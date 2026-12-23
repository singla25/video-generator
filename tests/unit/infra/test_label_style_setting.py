"""The ``label_style`` setting: none (default, DD-60), bubble or band (DD-32). LS-S-*."""

from __future__ import annotations

import secrets
from typing import Any

import pytest
from pydantic import SecretStr, ValidationError

from vidgen.settings import Settings


def build(**overrides: Any) -> Settings:
    """Settings with throwaway secrets."""
    values: dict[str, Any] = {
        "creator_entity": "Test Creator Org",
        "encryption_key": SecretStr(secrets.token_hex(32)),
        "index_key": SecretStr(secrets.token_hex(32)),
        "session_secret": SecretStr(secrets.token_hex(32)),
        "admin_password_hash": SecretStr("x"),
    }
    values.update(overrides)
    return Settings(**values)


def test_label_style_defaults_to_no_visible_label(monkeypatch: pytest.MonkeyPatch) -> None:
    """LS-S-P1."""
    monkeypatch.delenv("VIDGEN_LABEL_STYLE", raising=False)
    assert build().label_style == "none"


@pytest.mark.parametrize("value", ["none", "bubble", "band"])
def test_label_style_accepts_each_style(value: str) -> None:
    """LS-S-P2."""
    assert build(label_style=value).label_style == value


def test_label_style_reads_the_environment_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """LS-S-P3."""
    monkeypatch.setenv("VIDGEN_LABEL_STYLE", "band")
    assert build().label_style == "band"


@pytest.mark.parametrize("value", ["", "BAND", "Bubble", " band", "bar", "None", "stripe"])
def test_label_style_rejects_anything_else(value: str) -> None:
    """LS-S-N1: no silent fallback for a typo (a typo must not drop a wanted label)."""
    with pytest.raises(ValidationError, match="label_style"):
        build(label_style=value)


def test_band_share_is_still_validated_when_the_style_is_bubble() -> None:
    """LS-S-E1: switching style must not open a way to a sub-10 % band setting."""
    with pytest.raises(ValidationError, match="label_band_share"):
        build(label_style="bubble", label_band_share=0.05)
