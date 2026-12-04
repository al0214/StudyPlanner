DAY = "2026-12-02"


def test_create_and_list_todos(client):
    first = client.post("/api/todos", json={"date": DAY, "title": "수학 문제 풀기"}).json()
    client.post("/api/todos", json={"date": DAY, "title": "영어 단어 암기"})
    client.post("/api/todos", json={"date": "2026-12-01", "title": "다른 날짜"})

    todos = client.get("/api/todos", params={"date": DAY}).json()
    assert [todo["title"] for todo in todos] == ["수학 문제 풀기", "영어 단어 암기"]
    assert todos[0]["id"] == first["id"]
    assert todos[0]["done"] is False


def test_patch_and_delete_todo(client):
    todo_id = client.post("/api/todos", json={"date": DAY, "title": "국어 읽기"}).json()["id"]

    patched = client.patch(f"/api/todos/{todo_id}", json={"done": True})
    assert patched.status_code == 200
    assert patched.json()["done"] is True

    renamed = client.patch(f"/api/todos/{todo_id}", json={"title": "국어 복습"})
    assert renamed.json()["title"] == "국어 복습"
    assert renamed.json()["done"] is True

    assert client.delete(f"/api/todos/{todo_id}").status_code == 204
    assert client.patch(f"/api/todos/{todo_id}", json={"done": False}).status_code == 404


def test_empty_title_is_rejected(client):
    response = client.post("/api/todos", json={"date": DAY, "title": "  "})
    assert response.status_code == 422
