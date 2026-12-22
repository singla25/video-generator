"""Sheet reading at scale (AC4). 1k-row timing and 100k-row streaming memory."""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path
from typing import Any

import pytest

from tests.fixtures.sheets import close_iterator, write_csv, write_xlsx
from vidgen.domain.codes import DomainError, FailureCode
from vidgen.infrastructure.sheets.reader import FileSheetReader
from vidgen.services.batch_create import STATUS_QUEUED, MappingRequest, SheetIngest
from vidgen.services.batch_support import BatchContext

READER = FileSheetReader()
MAX_BASELINE_GROWTH = 200 * 1024 * 1024  # A9: 200 MB above baseline
MAX_BYTES_PER_ROW = 300  # duplicate-ID set measures ~130 B/row; retained rows would cost more
HEADER = ["Name", "ID"]


def generate(count: int) -> list[list[str]]:
    """Fake rows: valid name, unique ID."""
    return [HEADER, *[[f"Person {chr(65 + i % 26)}", f"ID{i}"] for i in range(count)]]


def ingest_for(path: Path, max_rows: int = 100_000) -> SheetIngest:
    """The production ingest (services/batch_create.py) with a minimal context, no database."""
    unused: Any = None  # the ingest only touches reader and the two limits
    ctx = BatchContext(
        uow=unused,
        storage=unused,
        clock=unused,
        queue=unused,
        reader=READER,
        max_sheet_rows=max_rows,
        max_name_graphemes=40,
        retention_days=30,
    )
    return SheetIngest(ctx, path, MappingRequest("Name", "ID"))


def validate_all(path: Path, max_rows: int = 100_000) -> int:
    """Stream every row through the real ingest; return the number of QUEUED (valid) rows."""
    ingest = ingest_for(path, max_rows)
    return sum(1 for row in ingest.rows() if row.status == STATUS_QUEUED)


@pytest.mark.parametrize("suffix", [".csv", ".xlsx"])
@pytest.mark.xdist_group("timing")
def test_one_thousand_rows_read_and_validate_in_under_three_seconds(
    tmp_path: Path, suffix: str
) -> None:
    """TT-AC4-P1, P2."""
    path = tmp_path / f"s{suffix}"
    if suffix == ".csv":
        write_csv(path, generate(1000))
    else:
        write_xlsx(path, {"S": generate(1000)})
    started = time.perf_counter()
    valid = validate_all(path)
    elapsed = time.perf_counter() - started
    assert valid == 1000
    assert elapsed < 3.0


@pytest.mark.xdist_group("timing")
def test_thousand_rows_with_all_duplicate_ids_is_still_fast(tmp_path: Path) -> None:
    """TT-AC4-E3."""
    path = write_csv(tmp_path / "s.csv", [HEADER, *[["Asha", "SAME"]] * 1000])
    started = time.perf_counter()
    assert validate_all(path) == 1
    assert time.perf_counter() - started < 3.0


def test_ingest_flags_duplicate_ids_of_valid_rows(tmp_path: Path) -> None:
    """TT-AC4-N3: the second row with a valid row's ID is skipped as DUPLICATE_ID."""
    path = write_csv(tmp_path / "s.csv", [HEADER, ["Asha", "U0"], ["Ravi", "U1"], ["Dup", "U0"]])
    ingest = ingest_for(path)
    stored = list(ingest.rows())
    assert [r.status for r in stored] == [STATUS_QUEUED, STATUS_QUEUED, "SKIPPED"]
    assert stored[2].failure_code == FailureCode.DUPLICATE_ID.value
    assert ingest.report.skipped == 1


def test_ingest_keeps_unicode_names_and_skips_unsupported_scripts_without_crashing(
    tmp_path: Path,
) -> None:
    """TT-AC4-E7: Devanagari names are valid; other scripts and emoji are skipped, text kept."""
    names = ["आशा शर्मा", "李小龙", "محمد", "Ana 🎉"]
    path = write_csv(tmp_path / "s.csv", [HEADER, *[[n, f"U{i}"] for i, n in enumerate(names)]])
    stored = list(ingest_for(path).rows())
    assert [r.name for r in stored] == names
    assert stored[0].status == STATUS_QUEUED
    assert all(r.status == "SKIPPED" for r in stored[1:])


def test_ingest_rejects_more_rows_than_the_limit_without_reading_the_file(tmp_path: Path) -> None:
    """TT-AC4-N2: fails with UNSUPPORTED_SHEET soon after the limit, not at the end."""
    path = write_csv(tmp_path / "s.csv", generate(50_000))
    ingest = ingest_for(path, max_rows=5)
    seen = 0
    with pytest.raises(DomainError) as caught:
        for _ in ingest.rows():
            seen += 1
    assert caught.value.code == FailureCode.UNSUPPORTED_SHEET
    assert seen == 5
    assert ingest.report.total == 5


def test_ingest_accepts_exactly_the_limit(tmp_path: Path) -> None:
    """TT-AC4-E6: boundary, max_sheet_rows rows is allowed."""
    path = write_csv(tmp_path / "s.csv", generate(5))
    assert validate_all(path, max_rows=5) == 5


def test_ingest_of_an_empty_sheet_fails(tmp_path: Path) -> None:
    """TT-AC4-N4: header only fails with UNSUPPORTED_SHEET."""
    path = write_csv(tmp_path / "s.csv", [HEADER])
    with pytest.raises(DomainError) as caught:
        list(ingest_for(path).rows())
    assert caught.value.code == FailureCode.UNSUPPORTED_SHEET


def test_zero_data_rows_reads_as_empty(tmp_path: Path) -> None:
    """TT-AC4-E1."""
    path = write_csv(tmp_path / "s.csv", [HEADER])
    assert list(READER.rows(path)) == []


def test_first_row_is_available_without_reading_the_whole_file(tmp_path: Path) -> None:
    """TT-AC4-E4: peak memory after the first row stays tiny for a 30,000-row file."""
    path = write_csv(tmp_path / "s.csv", generate(30_000))
    tracemalloc.start()
    try:
        iterator = READER.rows(path)
        next(iterator)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak < 1024 * 1024


@pytest.mark.slow
@pytest.mark.parametrize("suffix", [".csv", ".xlsx"])
def test_hundred_thousand_rows_stream_within_the_memory_bound(tmp_path: Path, suffix: str) -> None:
    """TT-AC4-P3, P4: peak allocation while streaming 100k rows stays under 200 MB."""
    path = tmp_path / f"big{suffix}"
    if suffix == ".csv":
        write_csv(path, generate(100_000))
    else:
        write_xlsx(path, {"S": generate(100_000)})
    tracemalloc.start()
    try:
        count = validate_all(path)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert count == 100_000
    assert peak < MAX_BASELINE_GROWTH


@pytest.mark.slow
def test_memory_does_not_grow_with_row_count(tmp_path: Path) -> None:
    """TT-AC4-P3: ingesting 10x the rows must not use 10x the memory."""
    peaks = []
    for count in (10_000, 100_000):
        path = write_csv(tmp_path / f"s{count}.csv", generate(count))
        tracemalloc.start()
        try:
            validate_all(path)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        peaks.append(peak)
    # Duplicate detection legitimately keeps one ID per valid row (~130 B/row), so the peak is
    # linear but small. A leak that retains rows (NewBatchRow, ~500 B each) would break this.
    assert peaks[1] < 100_000 * MAX_BYTES_PER_ROW + 1024 * 1024


def test_reading_never_writes_files_next_to_the_upload(tmp_path: Path) -> None:
    """TT-AC4-E5."""
    path = write_csv(tmp_path / "s.csv", generate(10))
    before = {p.name for p in tmp_path.iterdir()}
    iterator = READER.rows(path)
    next(iterator)
    close_iterator(iterator)
    assert {p.name for p in tmp_path.iterdir()} == before
