"""The video library: finished videos outlive templates and batches (approved 2026-12-24)."""

from __future__ import annotations

import csv
import io
import zipfile
from datetime import timedelta
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    approve_preview,
    create_batch,
    finish_row,
    new_batch,
    people,
    post_action,
    row_status,
    set_batch,
    start,
    table_count,
    usable_template,
)
from tests.integration.api.conftest import Env
from vidgen.infrastructure.db.models import Batch, BatchRow, ConsentRecord, Template

DAY = timedelta(days=1)
UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"


def made_batch(
    env: Env,
    db: Engine,
    *,
    template_id: str | None = None,
    rows: int = 2,
    finished: int | None = None,
    status: str = "COMPLETED",
) -> str:
    """A started batch with ``finished`` rendered videos, in the given state."""
    template_id = template_id or usable_template(env)
    batch_id = new_batch(env, people(rows), template_id=template_id)
    approve_preview(env, batch_id)
    assert start(env, batch_id, key=f"k-{batch_id}").status_code == 200
    for index in range(rows if finished is None else finished):
        key = env.storage.write(f"out-{batch_id}/{index}.mp4", io.BytesIO(b"VIDEO-%d" % index))
        finish_row(db, batch_id, index + 2, at=env.clock.now(), output_key=key)
    set_batch(db, batch_id, status=status, finished_at=env.clock.now())
    return batch_id


def videos(env: Env, view: str = "current", **params: Any) -> list[dict[str, Any]]:
    response = env.client.get("/videos", params={"view": view, **params})
    assert response.status_code == 200, response.text
    found: list[dict[str, Any]] = response.json()["videos"]
    return found


def bin_video(env: Env, video_id: str) -> Any:
    return env.client.delete(f"/videos/{video_id}", headers=env.csrf)


def restore(env: Env, video_id: str) -> Any:
    return env.client.post(f"/videos/{video_id}/restore", headers=env.csrf)


def outputs(env: Env) -> set[str]:
    return {key for key in env.storage.files if key.startswith("out-")}


def purge(env: Env) -> int:
    return int(env.app.state.container.batches.run_retention())


def delete_batch(env: Env, batch_id: str) -> None:
    assert env.client.delete(f"/batches/{batch_id}", headers=env.csrf).status_code == 204


def delete_template(env: Env, template_id: str) -> Any:
    return env.client.delete(f"/templates/{template_id}", headers=env.csrf)


# ---- the two lists ---------------------------------------------------------------------


def test_current_lists_every_finished_video_across_batches(env: Env, db: Engine) -> None:
    first = made_batch(env, db, rows=2, finished=1)
    second = made_batch(env, db, rows=1)
    found = videos(env)
    assert {(v["batch_id"], v["row_number"]) for v in found} == {(first, 2), (second, 2)}
    assert all(v["name"] and v["voter_id"] and v["deleted_at"] is None for v in found)
    assert videos(env, "deleted") == []


def test_the_list_is_paged(env: Env, db: Engine) -> None:
    made_batch(env, db, rows=3)
    response = env.client.get("/videos", params={"page": 2, "page_size": 2}).json()
    assert (response["total"], response["total_pages"], len(response["videos"])) == (3, 2, 1)


def test_an_unknown_view_is_refused(env: Env) -> None:
    assert env.client.get("/videos", params={"view": "bin"}).status_code == 422


def test_videos_need_a_session_and_a_csrf_token(env: Env, db: Engine) -> None:
    made_batch(env, db, rows=1)
    video_id = videos(env)[0]["id"]
    assert env.client.delete(f"/videos/{video_id}").status_code == 403
    assert env.client_from("10.4.4.4").get("/videos").status_code == 401


def test_a_video_can_be_watched_and_downloaded_in_either_list(env: Env, db: Engine) -> None:
    made_batch(env, db, rows=1)
    video_id = videos(env)[0]["id"]
    for _ in range(2):
        response = env.client.get(f"/videos/{video_id}/file")
        assert response.status_code == 200
        assert response.content == b"VIDEO-0"
        assert response.headers["content-type"] == "video/mp4"
        assert "ID" in response.headers["content-disposition"]
        assert bin_video(env, video_id).status_code in (204, 409)


# ---- soft delete and restore -----------------------------------------------------------


def test_deleting_a_video_moves_it_and_keeps_the_file(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=2)
    video = next(v for v in videos(env) if v["row_number"] == 2)
    assert bin_video(env, video["id"]).status_code == 204
    assert [v["row_number"] for v in videos(env)] == [3]
    [gone] = videos(env, "deleted")
    assert gone["id"] == video["id"]
    assert gone["deleted_at"] is not None and gone["purge_at"] > gone["deleted_at"]
    assert len(outputs(env)) == 2
    assert env.client.get(f"/batches/{batch_id}/rows/2/video").status_code == 409
    rows = env.client.get(f"/batches/{batch_id}/rows").json()["rows"]
    assert [r["video_deleted"] for r in rows] == [True, False]


def test_a_deleted_video_is_left_out_of_the_zip(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=2)
    bin_video(env, next(v for v in videos(env) if v["row_number"] == 2)["id"])
    response = env.client.get(f"/batches/{batch_id}/download.zip")
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        manifest = archive.read("manifest.csv").decode("utf-8-sig")
    assert len(names) == 2
    files = [line["file_name"] for line in csv.DictReader(io.StringIO(manifest))]
    assert files[0] == "" and files[1] != ""


def test_restore_brings_a_video_back(env: Env, db: Engine) -> None:
    made_batch(env, db, rows=1)
    video_id = videos(env)[0]["id"]
    bin_video(env, video_id)
    assert restore(env, video_id).status_code == 204
    assert [v["id"] for v in videos(env)] == [video_id]
    assert videos(env, "deleted") == []


def test_wrong_state_and_unknown_video(env: Env, db: Engine) -> None:
    made_batch(env, db, rows=1)
    video_id = videos(env)[0]["id"]
    assert restore(env, video_id).status_code == 409
    assert bin_video(env, video_id).status_code == 204
    assert bin_video(env, video_id).status_code == 409
    assert bin_video(env, UNKNOWN_ID).status_code == 404
    assert restore(env, UNKNOWN_ID).status_code == 404
    assert env.client.get(f"/videos/{UNKNOWN_ID}/file").status_code == 404


# ---- permanent removal ------------------------------------------------------------------


def test_a_video_is_removed_for_good_after_thirty_days_in_deleted(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=2)
    video_id = next(v for v in videos(env) if v["row_number"] == 2)["id"]
    bin_video(env, video_id)
    env.advance(days=30)
    purge(env)
    assert len(videos(env, "deleted")) == 1
    env.advance(seconds=1)
    purge(env)
    assert videos(env, "deleted") == []
    assert len(outputs(env)) == 1
    assert restore(env, video_id).status_code == 404
    assert env.client.get(f"/batches/{batch_id}").status_code == 200
    assert env.client.get("/audit", params={"action": "VIDEO_PURGED"}).json()["entries"]


def test_a_finished_batch_and_its_videos_are_kept_however_old(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=2)
    env.advance(days=400)
    assert purge(env) == 0
    assert env.client.get(f"/batches/{batch_id}").status_code == 200
    assert len(videos(env)) == 2


def test_a_long_paused_batch_with_videos_is_cancelled_not_deleted(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=3, finished=1, status="RUNNING")
    assert post_action(env, batch_id, "pause").status_code == 200
    env.advance(days=31)
    assert purge(env) == 0
    assert env.client.get(f"/batches/{batch_id}").json()["status"] == "CANCELLED"
    assert sorted(row_status(db, batch_id).values()) == ["CANCELLED", "CANCELLED", "COMPLETED"]
    assert len(videos(env)) == 1


# ---- deleting a batch -------------------------------------------------------------------


def test_deleting_a_batch_moves_its_videos_to_deleted(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=2)
    delete_batch(env, batch_id)
    assert env.client.get(f"/batches/{batch_id}").status_code == 404
    assert env.client.get("/batches").json()["batches"] == []
    assert env.client.delete(f"/batches/{batch_id}", headers=env.csrf).status_code == 404
    assert videos(env) == []
    found = videos(env, "deleted")
    assert len(found) == 2 and all(v["batch_available"] is False for v in found)
    assert len(outputs(env)) == 2
    assert not any(k.startswith(("previews/", "batches/")) for k in env.storage.files)

    assert restore(env, found[0]["id"]).status_code == 204
    assert len(videos(env)) == 1


def test_a_deleted_batch_goes_for_good_with_its_last_video(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=2)
    delete_batch(env, batch_id)
    env.advance(days=31)
    purge(env)
    assert table_count(db, Batch) == 0
    assert table_count(db, BatchRow) == 0
    assert outputs(env) == set()


def test_deleting_a_running_batch_cancels_what_is_waiting(env: Env, db: Engine) -> None:
    batch_id = made_batch(env, db, rows=3, finished=1, status="RUNNING")
    delete_batch(env, batch_id)
    assert sorted(row_status(db, batch_id).values()) == ["CANCELLED", "CANCELLED", "COMPLETED"]
    assert env.app.state.container.batches.run_retention() == 0


# ---- deleting a template ----------------------------------------------------------------


@pytest.mark.parametrize("status", ["COMPLETED", "CANCELLED", "DRAFT"])
def test_a_template_can_be_deleted_and_its_videos_stay(env: Env, db: Engine, status: str) -> None:
    template_id = usable_template(env)
    batch_id = made_batch(env, db, template_id=template_id, rows=1, status=status)
    assert delete_template(env, template_id).status_code == 204
    assert env.client.get("/templates").json()["templates"] == []
    assert env.client.get(f"/templates/{template_id}").status_code == 404
    assert delete_template(env, template_id).status_code == 404
    assert len(videos(env)) == 1
    assert env.client.get(f"/batches/{batch_id}").status_code == 200
    assert env.client.get(f"/batches/{batch_id}/rows/2/video").status_code == 200


@pytest.mark.parametrize("status", ["RUNNING", "PAUSED"])
def test_a_template_still_making_videos_is_kept(env: Env, db: Engine, status: str) -> None:
    template_id = usable_template(env)
    made_batch(env, db, template_id=template_id, rows=2, finished=1, status=status)
    response = delete_template(env, template_id)
    assert response.status_code == 409
    assert response.json()["code"] == "TEMPLATE_IN_USE"


def test_a_deleted_template_cannot_start_new_work(env: Env) -> None:
    template_id = usable_template(env)
    draft = new_batch(env, people(1), template_id=template_id)
    assert delete_template(env, template_id).status_code == 204
    assert post_action(env, draft, "preview").status_code == 404
    assert create_batch(env, template_id, people(1)).status_code == 404


def test_a_deleted_templates_name_can_be_used_again(env: Env, db: Engine) -> None:
    template_id = usable_template(env)
    renamed = env.client.put(
        f"/templates/{template_id}/display-name", json={"display_name": "Diwali"}, headers=env.csrf
    )
    assert renamed.status_code == 200
    made_batch(env, db, template_id=template_id, rows=1)
    delete_template(env, template_id)
    other = usable_template(env)
    again = env.client.put(
        f"/templates/{other}/display-name", json={"display_name": "Diwali"}, headers=env.csrf
    )
    assert again.status_code == 200, again.text


def test_the_templates_files_go_with_the_last_batch_that_needed_them(env: Env, db: Engine) -> None:
    template_id = usable_template(env)
    template_files = set(env.storage.files)
    batch_id = made_batch(env, db, template_id=template_id, rows=1)
    delete_template(env, template_id)
    assert template_files <= set(env.storage.files)
    delete_batch(env, batch_id)
    assert template_files <= set(env.storage.files)
    env.advance(days=31)
    purge(env)
    assert env.storage.files == {}
    assert table_count(db, Template) == 0
    assert table_count(db, ConsentRecord) == 0


def test_a_video_id_is_a_row_id(env: Env, db: Engine) -> None:
    made_batch(env, db, rows=1)
    assert UUID(videos(env)[0]["id"])
