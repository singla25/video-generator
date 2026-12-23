"""V1 polish through the API: curly apostrophes, download names, Excel-safe CSV, long words."""

from __future__ import annotations

import io
import zipfile
from datetime import UTC, datetime
from urllib.parse import quote

from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    finish_row,
    new_batch,
    people,
    running_batch,
)
from tests.integration.api.conftest import Env
from tests.integration.api.helpers import upload_template
from vidgen.infrastructure.db.uow import get_engine

UTF8_MARK = b"\xef\xbb\xbf"
NOON = datetime(2026, 12, 23, 12, tzinfo=UTC)


def finished_batch(env: Env, db: Engine) -> str:
    """A batch with one finished video."""
    batch_id = running_batch(env, people(1))
    key = env.storage.write("out/ID1.mp4", io.BytesIO(b"video"))
    finish_row(db, batch_id, 2, at=NOON, output_key=key)
    return batch_id


def test_a_curly_apostrophe_from_excel_is_accepted_and_stored_plain(env: Env) -> None:
    """O'Brien typed in Excel."""
    batch_id = new_batch(env, [["O\u2019Brien", "A1"]])
    rows = env.client.get(f"/batches/{batch_id}/rows").json()["rows"]
    assert (rows[0]["name"], rows[0]["status"]) == ("O'Brien", "QUEUED")


def test_a_row_with_only_dashes_is_skipped_with_a_reason(env: Env) -> None:
    """The rest of the sheet still works."""
    batch_id = new_batch(env, [["Asha", "A1"], ["---", "A2"]])
    report = env.client.get(f"/batches/{batch_id}/report").json()
    assert report["valid_rows"] == 1
    assert "no letters" in report["problems"][0]["message"]


def test_the_zip_is_named_after_the_batch(env: Env, db: Engine) -> None:
    """The user's own name wins; Hindi survives; slashes do not."""
    batch_id = finished_batch(env, db)
    folder = env.client.get(f"/batches/{batch_id}").json()["folder_name"]
    header = env.client.get(f"/batches/{batch_id}/download.zip").headers["content-disposition"]
    assert f'filename="{folder}.zip"' in header
    title = {"title": "वार्ड 4/5"}
    assert env.client.patch(f"/batches/{batch_id}", json=title, headers=env.csrf).status_code == 200
    header = env.client.get(f"/batches/{batch_id}/download.zip").headers["content-disposition"]
    assert quote("वार्ड_4_5.zip", safe="") in header


def test_both_csv_files_open_with_hindi_names_in_excel(env: Env, db: Engine) -> None:
    """Excel needs the UTF-8 mark at the start."""
    batch_id = finished_batch(env, db)
    archive = zipfile.ZipFile(
        io.BytesIO(env.client.get(f"/batches/{batch_id}/download.zip").content)
    )
    assert archive.read("manifest.csv").startswith(UTF8_MARK + b"row_number")
    failures = env.client.get(f"/batches/{batch_id}/failures.csv").content
    assert failures.startswith(UTF8_MARK + b"row_number")


def test_a_word_longer_than_its_column_is_refused_not_a_server_error(env: Env) -> None:
    """It used to be a 500 with the word in the log."""
    assert upload_template(env, original_name="x" * 201).status_code == 422
    assert upload_template(env, original_name="x" * 200).status_code == 201


def test_database_errors_never_carry_values() -> None:
    """SQLAlchemy would otherwise print names and IDs in an error text."""
    assert get_engine("postgresql+psycopg://u:p@127.0.0.1:1/none_test").hide_parameters
