from datetime import date, timedelta


def test_stats_with_logs(client):
    today = date.today()
    day = lambda offset: (today - timedelta(days=offset)).isoformat()

    client.post("/api/logs", json={"date": day(0), "subject": "영어", "minutes": 60, "start_time": "09:00:00", "end_time": "10:00:00"})
    client.post("/api/logs", json={"date": day(0), "subject": "수학", "minutes": 30, "start_time": "10:30:00", "end_time": "11:00:00"})
    client.post("/api/logs", json={"date": day(1), "subject": "영어", "minutes": 40})
    client.post("/api/logs", json={"date": day(2), "subject": "코딩", "minutes": 20})

    stats = client.get("/api/stats").json()
    assert stats["today_minutes"] == 90
    assert stats["total_minutes"] == 150
    assert stats["streak"] == 3
    assert stats["by_subject"][0] == {"subject": "영어", "minutes": 100}

    week_start = today - timedelta(days=today.weekday())
    expected_week = sum(
        minutes
        for offset, minutes in [(0, 90), (1, 40), (2, 20)]
        if today - timedelta(days=offset) >= week_start
    )
    assert stats["week_minutes"] == expected_week

    assert len(stats["last_7_days"]) == 7
    assert stats["last_7_days"][-1] == {"date": day(0), "minutes": 90}
    assert stats["last_7_days"][-3]["minutes"] == 20


def test_stats_without_logs(client):
    stats = client.get("/api/stats").json()
    assert stats["today_minutes"] == 0
    assert stats["week_minutes"] == 0
    assert stats["total_minutes"] == 0
    assert stats["streak"] == 0
    assert stats["by_subject"] == []
    assert len(stats["last_7_days"]) == 7
    assert all(item["minutes"] == 0 for item in stats["last_7_days"])


def test_calendar_period_totals_include_remaining_days_of_week_and_month(client):
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    month_start = today.replace(day=1)
    month_end = (today.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    logged_dates = {
        monday: 10,
        sunday: 20,
        month_start: 30,
        month_end: 40,
    }
    for logged_date, minutes in logged_dates.items():
        client.post(
            "/api/logs",
            json={"date": logged_date.isoformat(), "subject": "기간", "minutes": minutes},
        )

    week = client.get(f"/api/stats?today={today.isoformat()}&period=week").json()
    month = client.get(f"/api/stats?today={today.isoformat()}&period=month").json()
    assert week["week_minutes"] == sum(
        minutes for logged_date, minutes in logged_dates.items()
        if monday <= logged_date <= sunday
    )
    assert week["selected_period_minutes"] == week["week_minutes"]
    assert month["selected_period_minutes"] == sum(
        minutes for logged_date, minutes in logged_dates.items()
        if month_start <= logged_date <= month_end
    )


def test_stats_include_imported_roadmap_sessions_without_double_counting(client):
    today = date.today().isoformat()
    task_response = client.post(
        "/api/roadmap/tasks",
        json={"title": "통계용 일정", "tag": "🔢 수학", "subject": "수학"},
    )
    task_id = task_response.json()["id"]
    client.post(f"/api/roadmap/tasks/{task_id}/start")
    child_db = client.post(
        f"/api/roadmap/tasks/{task_id}/child-db", json={}
    ).json()
    row_response = client.post(
        f"/api/child-dbs/{child_db['id']}/rows",
        json={
            "title": "통계 목차",
            "start_time": f"{today}T09:00:00",
            "end_time": f"{today}T10:00:00",
        },
    )
    row_id = row_response.json()["id"]

    stats = client.get("/api/stats").json()
    assert stats["today_minutes"] == 60
    assert stats["total_minutes"] == 60
    assert stats["by_subject"][0] == {"subject": "수학", "minutes": 60}

    client.post(
        "/api/logs",
        json={
            "date": today,
            "subject": "수학",
            "minutes": 60,
            "memo": "목차 기록",
            "roadmap_task_id": task_id,
            "child_row_id": row_id,
        },
    )
    stats_after_linking_log = client.get("/api/stats").json()
    assert stats_after_linking_log["today_minutes"] == 60
    assert stats_after_linking_log["total_minutes"] == 60
