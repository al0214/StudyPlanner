# 스터디 플래너

FastAPI + React로 만든 일일 공부 기록 웹앱입니다. 공부 시간을 기록하고, 할 일을 관리하고, 통계 그래프로 꾸준함을 확인할 수 있습니다.

## 기능

- **공부 기록**: 날짜 · 과목 · 시간(분) · 메모 입력, 수정, 삭제
- **시간 범위 기록**: 시작·종료 시간을 입력하면 공부 구간이 캘린더에 표시됩니다
- **캘린더**: 주간 시간표(00:00~24:00)와 월간 달력 전환, 막대 클릭 시 기록 수정
- **대시보드**: 오늘/이번 주/연속 공부일 및 주·월·년·전체 누적 공부 시간
- **차트**: 최근 7일 공부 추이(막대그래프), 과목별 비중(도넛 차트)
- **할 일**: 날짜별 공부 목표 체크리스트, 완료율 표시
- **집중 타이머**: 25분/50분 집중, 5분 휴식. 완료 시 공부 기록 자동 저장
- **메인 로드맵**: Notion Study Planner의 메인 로드맵을 가져와 일정별 시작/완료 관리
- **자식 DB(강의 목차)**: 일정마다 강의/목차 DB를 연결하고, 모든 종료 시간이 채워지면 메인 일정 자동 완료 + 같은 태그의 다음 일정 자동 시작
- **오늘 공부 계획**: 진행 중인 로드맵의 목차를 오늘 일정으로 지정하고, 시작/종료 API 버튼으로 실제 시간을 기록. 종료 시 공부 기록과 통계도 자동 갱신
- **공부 위치 선택**: 공부 기록 시 로드맵 일정과 세부 목차를 선택해 어디서 공부했는지 저장
- **로드맵 통계**: 공부 기록과 연결된 자식 목차의 실제 시간을 중복 없이 통계에 반영
- **DB 관리 API**: API를 통한 실제 SQLite 시스템 테이블 조회·행 추가·셀 수정·행 삭제
- **로컬 백업**: `backend/study.sqlite3.bak` + `backend/backups/`에 SQLite 파일 백업

## 프로젝트 구조

```
.
├── pyproject.toml         # Poetry 의존성 및 pytest 설정
├── poetry.lock
├── backend/
│   ├── app/
│   │   ├── main.py        # create_app(), lifespan, 예외 처리
│   │   ├── config.py      # DB 경로, CORS 설정
│   │   ├── database.py    # 엔진/세션, init_db(), 마이그레이션
│   │   ├── models.py      # SQLAlchemy 모델 (로그/할 일/로드맵/자식 DB)
│   │   ├── schemas.py     # Pydantic 스키마 및 검증
│   │   ├── crud.py        # DB 조회/저장 함수
│   │   ├── errors.py      # 도메인 예외
│   │   ├── routers/       # logs, todos, stats, db_admin, roadmap API
│   │   ├── db_schemas.py  # 레거시 DB 스키마(미사용 UI)
│   │   └── services/      # 통계 집계, db_admin, roadmap 규칙
│   ├── scripts/           # Study Planner 마이그레이션/백업/로드맵 시드
│   ├── tests/             # pytest API 테스트
│   ├── backups/           # 타임스탬프 SQLite 백업 보관본
│   └── study.sqlite3      # 실행 시 자동 생성되는 DB 파일
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── api.js
    │   ├── utils.js
    │   └── components/
    └── vite.config.js     # /api → localhost:8000 프록시
```

## 실행 방법

터미널 2개를 엽니다.

**1) 백엔드 (http://127.0.0.1:8000)**

```bash
poetry install
poetry run uvicorn backend.app.main:app --reload --port 8000
```

**2) 프론트엔드 (http://localhost:5173)**

```bash
cd frontend
npm install
npm run dev
```

브라우저에서 <http://localhost:5173> 을 열면 됩니다. API 문서는 <http://127.0.0.1:8000/docs> 에서 확인할 수 있습니다.

> 이미 설치된 환경이라면 `poetry run uvicorn ...`만 실행하면 됩니다.

## Docker Compose로 실행

Docker Desktop이 실행 중인 상태에서 프로젝트 루트에서 실행합니다.

```bash
# 빌드 후 백엔드와 프런트엔드를 함께 시작
docker compose up --build -d

# 로그 확인
docker compose logs -f

# 종료
docker compose down
```

- 앱: <http://localhost:5173>
- API 문서: <http://localhost:8000/docs>
- 백엔드 이미지 빌드 때 `poetry install --only main --no-root`를 실행하고, 서버는 `poetry run uvicorn ...`으로 시작합니다.
- 호스트의 `backend/` 폴더를 컨테이너의 `/app/backend-data`에 바인드 마운트하고 DB 경로를 `/app/backend-data/study.sqlite3`로 설정합니다. DB와 백업 파일(`study.sqlite3.bak`, `backups/`)은 로컬의 `backend/`에 저장되어 컨테이너를 종료·삭제해도 유지됩니다. DB 파일이 아직 없는 새 clone에서도 SQLite가 마운트된 폴더 안에 생성하므로 `.bak` 파일이 없어도 Compose가 시작됩니다.
- 기존 로컬 서버가 8000 또는 5173 포트를 사용 중이면 먼저 종료하거나, 예를 들어 `API_PORT=8001 FRONTEND_PORT=5174 docker compose up --build`로 포트를 바꿔 실행하세요.

## 테스트

```bash
poetry run pytest
```

각 테스트는 인메모리 SQLite를 사용하므로 실제 `study.sqlite3` 데이터는 변경되지 않습니다.

## Study Planner 마이그레이션

`mi/HOME/Study Planner`의 메인 로드맵 CSV만 가져옵니다. 공부 일기와 고정 지출은 제외합니다.

```bash
# 건수만 확인 (행 데이터 변경 없음)
poetry run python -m backend.scripts.migrate_study_planner --dry-run

# 실제 적용 (먼저 자동 백업)
poetry run python -m backend.scripts.migrate_study_planner

# DATABASE 폴더의 수학/머신러닝/프로젝트/데이터분석 로드맵 가져오기
poetry run python -m backend.scripts.import_database_folder

# SQLite 파일 백업
poetry run python -m backend.scripts.backup_db
```

- 백업 위치: `backend/study.sqlite3.bak`
- 타임스탬프 보관본: `backend/backups/study-YYYYmmdd-HHMMSS.sqlite3`
- 마이그레이션은 `source_path + source_row` 기준으로 멱등이며, 이미 있는 행은 덮어쓰지 않습니다.

### DATABASE 폴더에서 가져온 로드맵 DB

`poetry run python -m backend.scripts.import_database_folder` 실행 시 아래 DB가 현재 스키마로 들어옵니다.

| 구분 | 메인 일정 | 자식 DB 행 수 |
|---|---|---:|
| 통합 | 통합 로드맵 28개 일정 | - |
| 수학 | 개념의 신 대수 | 56 |
| 수학 | 문제 풀이 | 58 |
| 수학 | [기초 수학] 중학도형수학 | 9 |
| 머신러닝 | [ML 교과서] 핸즈온 머신러닝 | 118 |
| 머신러닝 | [혼자 공부하는 머신러닝] 100% | 61 |
| 머신러닝 | [혼자 공부하는 머신러닝] 50% | 26 |
| 프로젝트 | FastAPI 로드맵 | 29 |
| 프로젝트 | 환경 지식 로드맵 | 10 |
| 데이터 분석 | 데이터분석 로드맵 | 12 |

- 원본 날짜/완료 값은 `raw_json`에 보존하고, 자식 행의 `end_time`은 비워 둡니다.
  (가져오기만으로 메인 일정이 자동 완료되지 않도록 하기 위함)
- 같은 이름의 자식 DB가 이미 있으면 건너뜁니다.
- 가져온 DB는 앱의 **로드맵** 탭에서 일정을 펼치면 확인·편집할 수 있습니다.

## 로드맵 자동 완료 규칙

1. 메인 일정에 자식 DB(강의 목차)를 연결합니다.
2. 자식 행을 1개 이상 추가하고 `종료 시간`을 모두 채웁니다.
3. 그러면 메인 일정의 `실제 종료일`이 자식의 마지막 종료 날짜로 설정되고 완료 처리됩니다.
4. 같은 태그의 다음 미완료 일정이 자동으로 시작됩니다. (`next_task_id` 우선, 없으면 예정 시작일/ID 순)
5. 자식이 0행이거나 종료 시간이 하나라도 비어 있으면 완료되지 않습니다.
6. 계획 일정(`scheduled_*`)은 덮어쓰지 않고 실제 일정(`actual_*`)만 갱신합니다.

## 시스템 테이블 편집 가이드라인

- 웹의 **DB** 탭은 실제 SQLite 테이블을 직접 조회·편집합니다.
- 셀 수정은 blur/Enter 시 자동 저장되고, 실패하면 화면 상단에 API 오류가 표시됩니다.
- 기본키(`id`)는 직접 수정하지 말고 `행 추가`를 사용하세요.
- 필수 컬럼을 비우면 `400` 오류가 나고 저장되지 않습니다.
- 날짜는 `YYYY-MM-DD`, 시간은 `HH:MM` 형식을 사용합니다.
- 행 삭제는 되돌릴 수 없으므로 먼저 백업하는 것을 권장합니다.
- `child_rows`의 종료 시간을 수정하면 메인 로드맵 자동 완료 규칙이 즉시 재계산됩니다.

## API

| Method | Endpoint | 설명 |
| --- | --- | --- |
| GET | `/api/health` | 서버 상태 확인 |
| GET | `/api/logs?date=YYYY-MM-DD` | 날짜별 공부 기록 조회 (`start`, `end`로 기간 조회도 가능) |
| POST | `/api/logs` | 공부 기록 추가 |
| PUT | `/api/logs/{id}` | 공부 기록 수정 |
| DELETE | `/api/logs/{id}` | 공부 기록 삭제 |
| GET | `/api/todos?date=YYYY-MM-DD` | 날짜별 할 일 조회 |
| POST | `/api/todos` | 할 일 추가 |
| PATCH | `/api/todos/{id}` | 할 일 수정(완료 처리) |
| DELETE | `/api/todos/{id}` | 할 일 삭제 |
| GET | `/api/stats?period=week\|month\|year\|total` | 오늘·주간·연속·누적 통계 |
| GET | `/api/roadmap/tasks` | 메인 로드맵 일정 조회 |
| POST | `/api/roadmap/tasks` | 메인 로드맵 일정 추가 |
| PATCH | `/api/roadmap/tasks/{id}` | 메인 로드맵 일정 수정 |
| DELETE | `/api/roadmap/tasks/{id}` | 메인 로드맵 일정 삭제 |
| POST | `/api/roadmap/tasks/{id}/start` | 일정 시작 |
| POST | `/api/roadmap/tasks/{id}/finish` | 일정 완료 |
| GET | `/api/roadmap/options` | 공부 기록용 일정·세부 목차 목록 |
| GET | `/api/roadmap/plans?scheduled_date=YYYY-MM-DD` | 해당 날짜의 공부 예정 목록 |
| POST | `/api/roadmap/plans` | 진행 중 로드맵 목차를 오늘 일정으로 지정 (`child_row_id`) |
| POST | `/api/roadmap/plans/{id}/start` | 현재 시각으로 공부 시작 |
| POST | `/api/roadmap/plans/{id}/finish` | 현재 시각으로 공부 종료 및 공부 기록 생성 |
| DELETE | `/api/roadmap/plans/{id}` | 시작 전 공부 예정 취소 |
| POST | `/api/roadmap/tasks/{id}/child-db` | 자식 DB 생성/연결 |
| GET | `/api/child-dbs/{id}/rows` | 강의 목차 조회 |
| POST | `/api/child-dbs/{id}/rows` | 강의 목차 추가 |
| PATCH | `/api/child-dbs/{id}/rows/{rowId}` | 강의 목차 수정(완료 규칙 자동 재계산) |
| DELETE | `/api/child-dbs/{id}/rows/{rowId}` | 강의 목차 삭제 |
| POST | `/api/child-dbs/{id}/recompute` | 완료 규칙 수동 재계산 |
| GET | `/api/db/system/tables` | 실제 SQLite 테이블 목록 |
| GET | `/api/db/system/tables/{name}` | 테이블 스키마·행 조회 |
| POST | `/api/db/system/tables/{name}/rows` | 행 추가 |
| PATCH | `/api/db/system/tables/{name}/rows/{rowid}` | 셀 수정 |
| DELETE | `/api/db/system/tables/{name}/rows/{rowid}` | 행 삭제 |

## 기술 스택

- Backend: FastAPI, SQLAlchemy, SQLite, Pydantic
- Frontend: React 19, Vite, Tailwind CSS v4, Recharts, Lucide React
