from datetime import datetime

from backend.app.database import get_db
from backend.app.services.roadmap import get_task
from backend.scripts import import_database_folder as importer
from backend.scripts.import_database_folder import parse_datetime_value, row_title


def test_parse_datetime_value_handles_notion_formats():
    assert parse_datetime_value("2026년 11월 30일 13:37 (GMT+9)") == datetime(2026, 11, 30, 13, 37)
    assert parse_datetime_value("2026년 9월 9일 0:50 (GMT+9)") == datetime(2026, 9, 9, 0, 50)
    assert parse_datetime_value("2026년 9월 9일 오후 4:00 (GMT+9)") == datetime(2026, 9, 9, 16, 0)
    assert parse_datetime_value("2026년 9월 9일 오전 12:50 (GMT+9)") == datetime(2026, 9, 9, 0, 50)
    assert parse_datetime_value("2026년 8월 11일") == datetime(2026, 8, 11, 0, 0)
    assert parse_datetime_value("") is None
    assert parse_datetime_value(None) is None


def test_row_title_combines_chapter_and_detail():
    assert (
        row_title({"목차": "1.1~1.4.2", "세부 목차": "머신러닝이란?"})
        == "1.1~1.4.2 · 머신러닝이란?"
    )
    assert row_title({"주차별 세부 목표 및 교재 목차 (TOC)": "01강 - 지수법칙"}) == (
        "01강 - 지수법칙"
    )


def test_reimport_preserves_edited_row_and_appends_new_rows(client, tmp_path, monkeypatch):
    task = client.post("/api/roadmap/tasks", json={"title": "테스트 일정"}).json()
    source = tmp_path / "강의.csv"
    monkeypatch.setattr(importer, "DATABASE_DIR", tmp_path)
    spec = {"name": "강의", "sources": [(".", "강의", None)]}

    def import_rows():
        session = client.app.dependency_overrides[get_db]()
        db = next(session)
        try:
            return importer.import_child_db(db, get_task(db, task["id"]), spec)
        finally:
            session.close()

    source.write_text("이름\n첫 강의\n", encoding="utf-8")
    assert import_rows()["created"] == 1
    child = client.get(f"/api/roadmap/tasks/{task['id']}/child-db").json()
    path = f"/api/child-dbs/{child['id']}/rows"
    row = client.get(path).json()[0]
    assert client.patch(f"{path}/{row['id']}", json={"title": "수정한 제목"}).is_success
    source.write_text("이름\n첫 강의\n새 강의\n", encoding="utf-8")
    assert import_rows()["created"] == 1
    assert import_rows()["created"] == 0
    rows = client.get(path).json()
    assert rows[0]["id"] == row["id"]
    assert [r["title"] for r in rows] == ["수정한 제목", "새 강의"]
