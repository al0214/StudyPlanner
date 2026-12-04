def test_custom_table_crud(client):
    response = client.post(
        "/api/db/tables",
        json={
            "name": "공부 노트",
            "columns": [
                {"name": "과목", "type": "text"},
                {"name": "시간", "type": "time_range"},
                {"name": "복습", "type": "checkbox"},
            ],
        },
    )
    assert response.status_code == 201
    table = response.json()
    assert table["name"] == "공부 노트"
    assert {column["name"] for column in table["columns"]} == {"과목", "시간", "복습"}
    table_id = table["id"]

    # 컬럼 추가
    response = client.post(f"/api/db/tables/{table_id}/columns", json={"name": "점수", "type": "number"})
    assert response.status_code == 200
    assert any(column["name"] == "점수" for column in response.json()["columns"])

    # 행 추가
    response = client.post(
        f"/api/db/tables/{table_id}/rows",
        json={"data": {"과목": "영어", "시간": {"start": "09:00", "end": "10:00"}, "복습": True, "점수": 90}},
    )
    assert response.status_code == 201
    row = response.json()
    assert row["data"]["과목"] == "영어"
    row_id = row["id"]

    # 셀 인라인 편집 (부분 업데이트)
    response = client.patch(f"/api/db/tables/{table_id}/rows/{row_id}", json={"data": {"점수": 95}})
    assert response.json()["data"]["점수"] == 95
    assert response.json()["data"]["과목"] == "영어"

    # 행 목록
    assert len(client.get(f"/api/db/tables/{table_id}/rows").json()) == 1

    # 컬럼 이름 변경 / 삭제
    score_column = next(c for c in client.get(f"/api/db/tables/{table_id}").json()["columns"] if c["name"] == "점수")
    assert client.patch(f"/api/db/tables/{table_id}/columns/{score_column['id']}", json={"name": "점수(점)"}).status_code == 200
    assert client.delete(f"/api/db/tables/{table_id}/columns/{score_column['id']}").status_code == 200

    # 행 삭제 / 테이블 삭제
    assert client.delete(f"/api/db/tables/{table_id}/rows/{row_id}").status_code == 204
    assert client.delete(f"/api/db/tables/{table_id}").status_code == 204
    assert client.get(f"/api/db/tables/{table_id}").status_code == 404


def test_duplicate_table_name_conflicts(client):
    payload = {"name": "중복", "columns": []}
    assert client.post("/api/db/tables", json=payload).status_code == 201
    assert client.post("/api/db/tables", json=payload).status_code == 409


def test_system_tables_listing(client):
    names = {table["name"] for table in client.get("/api/db/system/tables").json()}
    assert "study_logs" in names
    assert "todos" in names

    schema = client.get("/api/db/system/tables/study_logs").json()
    columns = {column["name"] for column in schema["columns"]}
    assert {"start_time", "end_time", "subject", "minutes", "date"} <= columns

    client.post("/api/logs", json={"date": "2026-12-02", "subject": "영어", "minutes": 30, "start_time": "09:00:00", "end_time": "09:30:00"})
    rows = client.get("/api/db/system/tables/study_logs").json()["rows"]
    assert rows[0]["subject"] == "영어"
    assert rows[0]["start_time"] == "09:00:00"

    assert client.get("/api/db/system/tables/not_a_table").status_code == 404


def test_system_table_row_write(client):
    created = client.post(
        "/api/db/system/tables/todos/rows",
        json={"values": {"date": "2026-12-02", "title": "시스템 테이블 추가", "done": 0}},
    )
    assert created.status_code == 201, created.text

    rows = client.get("/api/db/system/tables/todos").json()["rows"]
    row = next(item for item in rows if item["title"] == "시스템 테이블 추가")
    assert row["done"] == 0

    response = client.patch(
        f"/api/db/system/tables/todos/rows/{row['_rowid']}",
        json={"column": "done", "value": "true"},
    )
    assert response.status_code == 200, response.text
    rows = client.get("/api/db/system/tables/todos").json()["rows"]
    assert next(item for item in rows if item["_rowid"] == row["_rowid"])["done"] == 1

    assert (
        client.delete(f"/api/db/system/tables/todos/rows/{row['_rowid']}").status_code == 204
    )
    rows = client.get("/api/db/system/tables/todos").json()["rows"]
    assert all(item["_rowid"] != row["_rowid"] for item in rows)


def test_system_table_write_errors(client):
    response = client.post(
        "/api/db/system/tables/todos/rows",
        json={"values": {"존재하지않음": "값"}},
    )
    assert response.status_code == 400
    assert "존재하지 않는 컬럼" in response.json()["detail"]

    response = client.patch(
        "/api/db/system/tables/todos/rows/1",
        json={"column": "없는컬럼", "value": "값"},
    )
    assert response.status_code == 400

    response = client.post(
        "/api/db/system/tables/not_a_table/rows", json={"values": {}}
    )
    assert response.status_code == 404

