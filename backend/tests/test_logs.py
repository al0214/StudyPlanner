DAY = "2026-12-02"


def sample(**overrides):
    data = {
        "date": DAY,
        "subject": "영어",
        "minutes": 90,
        "memo": "단어 암기",
        "start_time": "09:00:00",
        "end_time": "10:30:00",
    }
    data.update(overrides)
    return data


def test_create_and_list_log(client):
    response = client.post("/api/logs", json=sample())
    assert response.status_code == 201
    created = response.json()
    assert created["subject"] == "영어"
    assert created["minutes"] == 90
    assert created["start_time"].startswith("09:00")
    assert created["end_time"].startswith("10:30")

    logs = client.get("/api/logs", params={"date": DAY}).json()
    assert [log["id"] for log in logs] == [created["id"]]
    assert client.get("/api/logs", params={"date": "2026-12-01"}).json() == []


def test_log_without_time_range_is_allowed(client):
    response = client.post("/api/logs", json={"date": DAY, "subject": "수학", "minutes": 30})
    assert response.status_code == 201
    assert response.json()["start_time"] is None
    assert response.json()["end_time"] is None


def test_update_and_delete_log(client):
    log_id = client.post("/api/logs", json=sample()).json()["id"]

    updated = client.put(f"/api/logs/{log_id}", json=sample(subject="국어", minutes=45))
    assert updated.status_code == 200
    assert updated.json()["subject"] == "국어"
    assert updated.json()["minutes"] == 45

    assert client.delete(f"/api/logs/{log_id}").status_code == 204
    assert client.get("/api/logs", params={"date": DAY}).json() == []
    assert client.delete(f"/api/logs/{log_id}").status_code == 404


def test_date_range_query(client):
    client.post("/api/logs", json=sample())
    client.post("/api/logs", json=sample(date="2026-12-05", subject="국어"))
    logs = client.get("/api/logs", params={"start": "2026-12-04", "end": "2026-12-06"}).json()
    assert [log["subject"] for log in logs] == ["국어"]


def test_invalid_time_range(client):
    partial = client.post("/api/logs", json=sample(end_time=None))
    reversed_range = client.post("/api/logs", json=sample(start_time="11:00:00", end_time="10:00:00"))
    zero_minutes = client.post("/api/logs", json=sample(minutes=0))

    assert partial.status_code == 422
    assert reversed_range.status_code == 422
    assert zero_minutes.status_code == 422
