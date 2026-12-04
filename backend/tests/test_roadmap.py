from datetime import date, datetime, timedelta

from backend.app.services import roadmap as roadmap_service


def _create_task(client, **overrides):
    payload = {
        "tag": "🔢 수학",
        "subject": "수학",
        "title": "개념의 신 대수",
        "scheduled_start": "2026-12-01",
        "scheduled_end": "2026-12-31",
        **overrides,
    }
    response = client.post("/api/roadmap/tasks", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_additional_child_db_preserves_primary_db_and_calendar_link(client):
    task = _create_task(client, title="공통수학 1")
    primary = client.post(
        f"/api/roadmap/tasks/{task['id']}/child-db",
        json={"name": "기존 DB"},
    ).json()

    response = client.post(
        f"/api/roadmap/tasks/{task['id']}/child-dbs",
        json={"name": "공통수학 1 강의"},
    )
    assert response.status_code == 201, response.text
    additional = response.json()
    assert additional["parent_task_id"] == task["id"]
    assert client.get(f"/api/roadmap/tasks/{task['id']}").json()["child_db_id"] == primary["id"]

    row = client.post(
        f"/api/child-dbs/{additional['id']}/rows",
        json={
            "seq": 1,
            "title": "01강",
            "start_time": "2026-12-01T09:00",
            "end_time": "2026-12-01T10:00",
        },
    )
    assert row.status_code == 201
    sessions = client.get(
        "/api/roadmap/calendar?start=2026-12-01&end=2026-12-01"
    ).json()
    assert any(session["title"] == "01강" for session in sessions)


def test_edit_study_plan_times_updates_row_and_study_log(client):
    task = _create_task(
        client,
        title="공통수학",
        actual_start=date.today().isoformat(),
    )
    child = client.post(
        f"/api/roadmap/tasks/{task['id']}/child-db",
        json={"name": "공통수학 DB"},
    ).json()
    row = client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={"seq": 1, "title": "1강"},
    ).json()
    plan = client.post("/api/roadmap/plans", json={"child_row_id": row["id"]}).json()

    response = client.put(
        f"/api/roadmap/plans/{plan['id']}/times",
        json={
            "actual_start": "2026-12-01T09:00:00",
            "actual_end": "2026-12-01T10:30:00",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["actual_start"] == "2026-12-01T09:00:00"
    updated_row = client.get(f"/api/child-dbs/{child['id']}/rows").json()[0]
    assert updated_row["done"] is True
    assert updated_row["end_time"] == "2026-12-01T10:30:00"
    logs = client.get(
        "/api/logs?start=2026-12-01&end=2026-12-01"
    ).json()
    assert any(log["memo"] == "로드맵: 1강" and log["minutes"] == 90 for log in logs)


def test_edit_problem_solving_times_updates_or_removes_log(client):
    plan = client.post(
        "/api/roadmap/plans/problem-solving",
        json={"title": "문제 풀이 시간 수정", "memo": "메모"},
    ).json()
    response = client.put(
        f"/api/roadmap/plans/problem-solving/{plan['id']}/times",
        json={
            "actual_start": "2026-12-01T11:00:00",
            "actual_end": "2026-12-01T12:00:00",
        },
    )
    assert response.status_code == 200, response.text
    logs = client.get(
        "/api/logs?start=2026-12-01&end=2026-12-01"
    ).json()
    matching = [log for log in logs if log["memo"] == "문제 풀이 시간 수정\n메모"]
    assert len(matching) == 1
    assert matching[0]["minutes"] == 60

    # 제목·메모가 같은 두 번째 계획을 시작했다가 초기화해도 첫 기록을 보존한다.
    other = client.post("/api/roadmap/plans/problem-solving",
                        json={"title": "문제 풀이 시간 수정", "memo": "메모"}).json()
    times_url = f"/api/roadmap/plans/problem-solving/{other['id']}/times"
    assert client.put(times_url, json={"actual_start": "2026-12-01T13:00", "actual_end": None}).is_success
    assert client.put(times_url, json={"actual_start": None, "actual_end": None}).is_success
    assert client.get("/api/logs?date=2026-12-01").json() == logs

    response = client.put(
        f"/api/roadmap/plans/problem-solving/{plan['id']}/times",
        json={"actual_start": "2026-12-01T11:05:00", "actual_end": None},
    )
    assert response.status_code == 200, response.text
    logs = client.get(
        "/api/logs?start=2026-12-01&end=2026-12-01"
    ).json()
    assert not any(log["memo"] == "문제 풀이 시간 수정\n메모" for log in logs)


def test_roadmap_child_completion_starts_next(client):
    first = _create_task(client, title="개념의 신 대수")
    second = _create_task(
        client,
        title="[미적분1] 함수의 극한",
        scheduled_start="2027-01-05",
        scheduled_end="2027-01-30",
    )

    response = client.post(
        f"/api/roadmap/tasks/{first['id']}/child-db", json={"name": "개념의 신 대수 DB"}
    )
    assert response.status_code == 201, response.text
    child = response.json()

    # 0행이면 완료가 아니다.
    status = client.get(f"/api/child-dbs/{child['id']}/status").json()
    assert status["total"] == 0
    assert status["all_end_filled"] is False

    row = client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={"seq": 1, "title": "지수와 로그", "start_time": "2026-12-01T09:00"},
    )
    assert row.status_code == 201

    # 아직 종료 시간이 없으므로 완료되지 않는다.
    task = client.get(f"/api/roadmap/tasks/{first['id']}").json()
    assert task["done"] is False

    client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={
            "seq": 2,
            "title": "삼각함수",
            "start_time": "2026-12-02T09:00",
            "end_time": "2026-12-02T10:30",
        },
    )
    # 1행이 남아 있으므로 여전히 미완료
    assert client.get(f"/api/roadmap/tasks/{first['id']}").json()["done"] is False

    # 마지막 종료 시간을 채우면 메인 완료 + 다음 일정 시작
    row1 = client.get(f"/api/child-dbs/{child['id']}/rows").json()[0]
    response = client.patch(
        f"/api/child-dbs/{child['id']}/rows/{row1['id']}",
        json={"end_time": "2026-12-05T10:30"},
    )
    assert response.status_code == 200, response.text

    parent = client.get(f"/api/roadmap/tasks/{first['id']}").json()
    assert parent["done"] is True
    assert parent["actual_end"] == "2026-12-05"
    assert parent["status"] == "done"

    nxt = client.get(f"/api/roadmap/tasks/{second['id']}").json()
    assert nxt["actual_start"] == "2026-12-05"
    assert nxt["status"] == "in_progress"
    # 계획 일정은 보존된다.
    assert nxt["scheduled_start"] == "2027-01-05"

    # 멱등: 다시 계산해도 결과가 같다.
    third = _create_task(client, title="세 번째 일정")
    status = client.post(f"/api/child-dbs/{child['id']}/recompute").json()
    assert status["all_end_filled"] is True
    assert status["parent_done"] is True
    assert client.get(f"/api/roadmap/tasks/{third['id']}").json()["actual_start"] is None
    assert client.get(f"/api/roadmap/tasks/{first['id']}").json()["actual_end"] == "2026-12-05"


def test_roadmap_next_task_id_has_priority(client):
    first = _create_task(client, title="1번")
    other = _create_task(client, title="2번", scheduled_start="2027-01-01")
    preferred = _create_task(client, title="3번", scheduled_start="2027-03-01")
    client.patch(f"/api/roadmap/tasks/{first['id']}", json={"next_task_id": preferred["id"]})

    child = client.post(f"/api/roadmap/tasks/{first['id']}/child-db", json={}).json()
    client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={"title": "완료", "end_time": "2026-12-10T10:00"},
    )

    assert client.get(f"/api/roadmap/tasks/{preferred['id']}").json()["actual_start"] == "2026-12-10"
    assert client.get(f"/api/roadmap/tasks/{other['id']}").json()["actual_start"] is None


def test_roadmap_rejects_invalid_child_time(client):
    task = _create_task(client)
    child = client.post(f"/api/roadmap/tasks/{task['id']}/child-db", json={}).json()
    response = client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={"title": "역순", "start_time": "2026-12-02T10:00", "end_time": "2026-12-02T09:00"},
    )
    assert response.status_code == 422


def test_roadmap_options_include_child_rows(client):
    task = _create_task(client)
    child = client.post(f"/api/roadmap/tasks/{task['id']}/child-db", json={}).json()
    client.post(f"/api/child-dbs/{child['id']}/rows", json={"title": "1강"})

    options = client.get("/api/roadmap/options").json()
    assert options[0]["child_rows"][0]["title"] == "1강"


def test_roadmap_actual_sessions_appear_in_calendar(client):
    task = _create_task(client, title="핸즈온 머신러닝")
    child = client.post(f"/api/roadmap/tasks/{task['id']}/child-db", json={}).json()
    client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={
            "title": "머신러닝이란?",
            "start_time": "2026-12-02T23:30",
            "end_time": "2026-12-03T00:30",
        },
    )

    response = client.get(
        "/api/roadmap/calendar?start=2026-12-02&end=2026-12-03"
    )
    assert response.status_code == 200
    sessions = response.json()
    assert len(sessions) == 2
    assert sessions[0]["date"] == "2026-12-02"
    assert sessions[0]["start_time"] == "23:30:00"
    assert sessions[0]["end_time"] == "00:00:00"
    assert sessions[1]["date"] == "2026-12-03"
    assert sessions[1]["start_time"] == "00:00:00"
    assert sessions[1]["end_time"] == "00:30:00"
    assert sessions[0]["source"] == "roadmap"


def test_study_plan_buttons_save_actual_times_and_update_stats(client, monkeypatch):
    task = _create_task(client, title="오늘 공부할 일정")
    client.post(f"/api/roadmap/tasks/{task['id']}/start")
    child = client.post(f"/api/roadmap/tasks/{task['id']}/child-db", json={}).json()
    row = client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={"seq": 1, "title": "오늘 공부할 목차"},
    ).json()

    created = client.post("/api/roadmap/plans", json={"child_row_id": row["id"]})
    assert created.status_code == 201, created.text
    plan = created.json()
    assert plan["scheduled_date"] == date.today().isoformat()

    class FrozenDateTime(datetime):
        current = datetime.now().replace(microsecond=0)

        @classmethod
        def now(cls, tz=None):
            return cls.current

    monkeypatch.setattr(roadmap_service, "datetime", FrozenDateTime)
    started = client.post(f"/api/roadmap/plans/{plan['id']}/start")
    assert started.status_code == 200, started.text
    assert started.json()["actual_start"] == FrozenDateTime.current.isoformat()

    FrozenDateTime.current += timedelta(minutes=27)
    finished = client.post(f"/api/roadmap/plans/{plan['id']}/finish")
    assert finished.status_code == 200, finished.text
    assert finished.json()["actual_end"] == FrozenDateTime.current.isoformat()

    logs = client.get(f"/api/logs?date={date.today().isoformat()}").json()
    assert len(logs) == 1
    assert logs[0]["minutes"] == 27
    assert logs[0]["roadmap_task_id"] == task["id"]
    stats = client.get("/api/stats?period=month").json()
    assert stats["today_minutes"] == 27
    assert stats["week_minutes"] == 27
    assert stats["selected_period_minutes"] == 27
    assert stats["selected_period"] == "month"


def test_problem_solving_plan_is_appended_and_becomes_study_log(client, monkeypatch):
    task = _create_task(client, title="로드맵 목차")
    client.post(f"/api/roadmap/tasks/{task['id']}/start")
    child = client.post(f"/api/roadmap/tasks/{task['id']}/child-db", json={}).json()
    row = client.post(
        f"/api/child-dbs/{child['id']}/rows",
        json={"seq": 1, "title": "로드맵 공부"},
    ).json()
    roadmap_plan = client.post(
        "/api/roadmap/plans", json={"child_row_id": row["id"]}
    ).json()

    created = client.post(
        "/api/roadmap/plans/problem-solving",
        json={"title": "이차함수 1~10번", "memo": "오답은 별도 정리"},
    )
    assert created.status_code == 201, created.text
    problem_plan = created.json()
    plans = client.get(f"/api/roadmap/plans?scheduled_date={date.today().isoformat()}").json()
    assert [plan["id"] for plan in plans] == [roadmap_plan["id"], problem_plan["id"]]
    assert plans[-1]["kind"] == "problem_solving"
    assert plans[-1]["child_title"] == "이차함수 1~10번"

    class FrozenDateTime(datetime):
        current = datetime.now().replace(microsecond=0)

        @classmethod
        def now(cls, tz=None):
            return cls.current

    monkeypatch.setattr(roadmap_service, "datetime", FrozenDateTime)
    started = client.post(
        f"/api/roadmap/plans/problem-solving/{problem_plan['id']}/start"
    )
    assert started.status_code == 200, started.text
    FrozenDateTime.current += timedelta(minutes=18)
    finished = client.post(
        f"/api/roadmap/plans/problem-solving/{problem_plan['id']}/finish"
    )
    assert finished.status_code == 200, finished.text

    logs = client.get(f"/api/logs?date={date.today().isoformat()}").json()
    assert len(logs) == 1
    assert logs[0]["subject"] == "문제 풀이"
    assert logs[0]["minutes"] == 18
    assert logs[0]["memo"] == "이차함수 1~10번\n오답은 별도 정리"
    stats = client.get("/api/stats").json()
    assert stats["today_minutes"] == 18
