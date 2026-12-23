"""Choosing a clean stretch of the template's room noise, and the graph that plays it."""

from __future__ import annotations

import pytest

from vidgen.domain.timing import TimingPlan
from vidgen.infrastructure.ffmpeg.facts import TemplateFacts
from vidgen.infrastructure.ffmpeg.graph import audio_graph
from vidgen.infrastructure.ffmpeg.room_tone import parse_levels, quiet_stretch

FACTS = TemplateFacts(4.0, "25/1", "h264", "yuv420p", 16000, "mono")
SLOT = (1.0, 2.0)
PLAN = TimingPlan(1.0, 0.0, 0.0, 0.0, 1.25, gap_s=0.25)
SPEECH = [-20.0] * 50  # one second, in frames of 20 ms


def test_the_longest_quiet_stretch_is_used_without_its_edges() -> None:
    """Positive: 40 ms at each end is left out, because speech fades in and out there."""
    levels = [*SPEECH, *[-55.0] * 25, *SPEECH, *[-54.0] * 50, *SPEECH]
    assert quiet_stretch(levels, None) == pytest.approx((2.54, 3.46))


def test_small_changes_in_the_noise_do_not_end_the_stretch() -> None:
    """Positive: real room noise moves by a few dB."""
    levels = [*SPEECH, *[-56.0, -53.0, -51.5] * 10, *SPEECH]
    assert quiet_stretch(levels, None) == pytest.approx((1.04, 1.56))


def test_a_breath_ends_the_stretch() -> None:
    """Negative: a soft breath is quiet, but it must not be heard again after the name."""
    levels = [*SPEECH, *[-55.0] * 20, *[-44.0] * 8, *[-55.0] * 30, *SPEECH]
    assert quiet_stretch(levels, None) == pytest.approx((1.60, 2.12))


def test_the_old_name_is_never_a_source() -> None:
    """Negative: a quiet moment inside the slot belongs to the name that is replaced."""
    levels = [*SPEECH, *[-55.0] * 50, *SPEECH, *[-55.0] * 25, *SPEECH]
    assert quiet_stretch(levels, (1.0, 2.0)) == pytest.approx((3.04, 3.46))


def test_silence_added_for_a_long_name_does_not_hide_the_room_noise() -> None:
    """Edge: a slowed slot holds silence; it may be more than a tenth of the whole template."""
    levels = [*SPEECH, *[float("-inf")] * 75, *SPEECH, *[-55.0] * 50, *SPEECH]
    assert quiet_stretch(levels, (1.0, 2.5)) == pytest.approx((3.54, 4.46))


def test_silence_added_in_another_slot_does_not_hide_it_either() -> None:
    """Edge: with two names, the other slowed slot is still silent when this one is made."""
    levels = [*SPEECH, *[-90.0] * 75, *SPEECH, *[-55.0] * 50, *SPEECH]
    assert quiet_stretch(levels, (4.5, 5.0)) == pytest.approx((3.54, 4.46))


@pytest.mark.parametrize(
    "levels",
    [
        [],
        SPEECH,
        [*SPEECH, *[-55.0] * 15, *SPEECH],
        [*SPEECH, *[-90.0] * 50, *SPEECH],
        [*SPEECH, *[float("-inf")] * 50, *SPEECH],
        [*SPEECH, *[-35.0] * 50, *SPEECH],
    ],
    ids=["no sound", "speech only", "too short", "almost silent", "silent", "too loud"],
)
def test_no_clean_quiet_part_means_no_room_noise(levels: list[float]) -> None:
    """Edge: the caller then keeps plain silence, as before."""
    assert quiet_stretch(levels, None) is None


def test_levels_are_read_from_the_tool_output() -> None:
    """Silence is reported as -inf; other lines are ignored."""
    text = (
        "frame:0 pts:0 pts_time:0\nlavfi.astats.Overall.RMS_level=-51.25\n"
        "frame:1 pts:320 pts_time:0.02\nlavfi.astats.Overall.RMS_level=-inf\n"
    )
    assert parse_levels(text) == [-51.25, float("-inf")]


def test_the_graph_plays_the_room_noise_under_the_whole_new_part() -> None:
    """Forward then backward, repeated, so there is no jump where it starts again."""
    graph = audio_graph(FACTS, SLOT, PLAN, 0.03, 0.0, (2.5, 3.0))
    assert "atrim=start_sample=40000:end_sample=48000" in graph
    assert "areverse" in graph
    assert "aloop=loop=-1:size=16000" in graph
    assert "amix=inputs=2:duration=first:normalize=0[mid]" in graph


def test_without_room_noise_the_graph_is_what_it_was() -> None:
    """No clean stretch: no extra input and no mixing."""
    graph = audio_graph(FACTS, SLOT, PLAN, 0.03, 0.0)
    assert graph == audio_graph(FACTS, SLOT, PLAN, 0.03, 0.0, None)
    assert "amix" not in graph
    assert "aloop" not in graph
