import json
from datetime import datetime, time

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from .. import db_schemas, models
from ..errors import ConflictError, NotFoundError

SYSTEM_TABLES = {
    "study_logs",
    "todos",
    "db_tables",
    "db_columns",
    "db_rows",
    "roadmap_tasks",
    "child_dbs",
    "child_rows",
    "enrollments",
}


# ---------- 커스텀(노션식) 테이블 ----------

def list_tables(db: Session) -> list[models.DbTable]:
    tables = db.query(models.DbTable).order_by(models.DbTable.id).all()
    for table in tables:
        table.columns.sort(key=lambda column: column.position)
    return tables


def get_table(db: Session, table_id: int) -> models.DbTable:
    table = db.query(models.DbTable).filter(models.DbTable.id == table_id).first()
    if table is None:
        raise NotFoundError("테이블을 찾을 수 없습니다")
    table.columns.sort(key=lambda column: column.position)
    return table


def table_out(table: models.DbTable) -> dict:
    return {
        "id": table.id,
        "name": table.name,
        "created_at": table.created_at,
        "columns": [
            {"id": c.id, "name": c.name, "type": c.type, "position": c.position}
            for c in table.columns
        ],
    }


def create_table(db: Session, payload: db_schemas.DbTableCreate) -> dict:
    if db.query(models.DbTable).filter(models.DbTable.name == payload.name.strip()).first():
        raise ConflictError("같은 이름의 테이블이 이미 있습니다")
    table = models.DbTable(name=payload.name.strip())
    db.add(table)
    db.commit()
    db.refresh(table)
    for position, column in enumerate(payload.columns):
        db.add(models.DbColumn(table_id=table.id, name=column.name.strip(), type=column.type, position=position))
    db.commit()
    return table_out(get_table(db, table.id))


def rename_table(db: Session, table_id: int, name: str) -> dict:
    table = get_table(db, table_id)
    table.name = name.strip()
    db.commit()
    return table_out(table)


def delete_table(db: Session, table_id: int) -> None:
    table = get_table(db, table_id)
    db.query(models.DbRow).filter(models.DbRow.table_id == table.id).delete()
    db.delete(table)  # ORM cascade + FK ondelete 처리
    db.commit()


def add_column(db: Session, table_id: int, payload: db_schemas.DbColumnCreate) -> dict:
    table = get_table(db, table_id)
    if any(column.name == payload.name.strip() for column in table.columns):
        raise ConflictError("같은 이름의 컬럼이 이미 있습니다")
    column = models.DbColumn(
        table_id=table.id,
        name=payload.name.strip(),
        type=payload.type,
        position=len(table.columns),
    )
    db.add(column)
    db.commit()
    return table_out(get_table(db, table.id))


def rename_column(db: Session, table_id: int, column_id: int, name: str) -> dict:
    table = get_table(db, table_id)
    column = next((c for c in table.columns if c.id == column_id), None)
    if column is None:
        raise NotFoundError("컬럼을 찾을 수 없습니다")
    column.name = name.strip()
    db.commit()
    return table_out(get_table(db, table.id))


def delete_column(db: Session, table_id: int, column_id: int) -> dict:
    table = get_table(db, table_id)
    column = next((c for c in table.columns if c.id == column_id), None)
    if column is None:
        raise NotFoundError("컬럼을 찾을 수 없습니다")
    db.delete(column)
    db.commit()
    return table_out(get_table(db, table_id))


def list_rows(db: Session, table_id: int) -> list[dict]:
    get_table(db, table_id)
    rows = db.query(models.DbRow).filter(models.DbRow.table_id == table_id).order_by(models.DbRow.id).all()
    return [row_out(row) for row in rows]


def row_out(row: models.DbRow) -> dict:
    return {
        "id": row.id,
        "table_id": row.table_id,
        "data": json.loads(row.data or "{}"),
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


def create_row(db: Session, table_id: int, payload: db_schemas.DbRowIn) -> dict:
    get_table(db, table_id)
    row = models.DbRow(table_id=table_id, data=json.dumps(payload.data, ensure_ascii=False))
    db.add(row)
    db.commit()
    db.refresh(row)
    return row_out(row)


def update_row(db: Session, table_id: int, row_id: int, payload: db_schemas.DbRowIn) -> dict:
    row = db.query(models.DbRow).filter(models.DbRow.table_id == table_id, models.DbRow.id == row_id).first()
    if row is None:
        raise NotFoundError("행을 찾을 수 없습니다")
    data = json.loads(row.data or "{}")
    data.update(payload.data)
    row.data = json.dumps(data, ensure_ascii=False)
    row.updated_at = datetime.now()
    db.commit()
    db.refresh(row)
    return row_out(row)


def delete_row(db: Session, table_id: int, row_id: int) -> None:
    row = db.query(models.DbRow).filter(models.DbRow.table_id == table_id, models.DbRow.id == row_id).first()
    if row is None:
        raise NotFoundError("행을 찾을 수 없습니다")
    db.delete(row)
    db.commit()


# ---------- 시스템(실제 SQLite) 테이블 조회 ----------

def list_system_tables(db: Session) -> list[dict]:
    inspector = inspect(db.get_bind())
    names = sorted(
        name for name in inspector.get_table_names() if not name.startswith("sqlite_")
    )
    return [{"name": name, "system": name in SYSTEM_TABLES} for name in names]


def _safe_table_name(db: Session, name: str) -> str:
    available = {table["name"] for table in list_system_tables(db)}
    if name not in available:
        raise NotFoundError("테이블을 찾을 수 없습니다")
    return name


def _normalize(value, column_type: str):
    if value is None:
        return None
    kind = column_type.upper()
    if kind == "TIME":
        try:
            return time.fromisoformat(str(value)).isoformat()
        except ValueError:
            return value
    if kind in {"DATE", "DATETIME"}:
        return str(value)
    return value


def get_system_table(db: Session, name: str, limit: int = 200) -> dict:
    table_name = _safe_table_name(db, name)
    inspector = inspect(db.get_bind())
    columns = inspector.get_columns(table_name)
    result = db.execute(text(f'SELECT rowid AS _rowid, * FROM "{table_name}" LIMIT :limit'), {"limit": limit})
    keys = list(result.keys())
    column_types = {column["name"]: str(column["type"]) for column in columns}
    rows = [
        {key: _normalize(value, column_types.get(key, "")) for key, value in zip(keys, row)}
        for row in result.fetchall()
    ]
    return {
        "name": table_name,
        "columns": [
            {
                "name": column["name"],
                "type": str(column["type"]),
                "nullable": column["nullable"],
                "primary_key": column["primary_key"],
            }
            for column in columns
        ],
        "rows": rows,
    }


def _system_columns(db: Session, table_name: str) -> dict[str, dict]:
    inspector = inspect(db.get_bind())
    return {column["name"]: column for column in inspector.get_columns(table_name)}


def _python_defaults(table_name: str) -> dict:
    """매핑된 테이블의 Python 기본값을 계산한다 (created_at, done 등)."""
    from ..database import Base  # 순환 임포트 방지

    table = Base.metadata.tables.get(table_name)
    if table is None:
        return {}

    values = {}
    for column in table.columns:
        if column.primary_key or column.nullable or column.server_default is not None:
            continue
        default = column.default
        if default is None:
            continue
        arg = default.arg
        try:
            values[column.name] = arg() if callable(arg) else arg
        except TypeError:
            try:
                values[column.name] = arg(None)
            except TypeError:
                continue
    return values


def _coerce(column_type: str, value):
    """SQLite 타입 친화도에 맞게 최소한으로 값을 정규화한다."""
    if value is None or value == "":
        return None
    kind = column_type.upper()
    if kind == "BOOLEAN":
        if isinstance(value, str):
            return 1 if value.lower() in {"1", "true", "yes", "on", "완료"} else 0
        return 1 if value else 0
    if kind in {"INTEGER", "BIGINT", "SMALLINT"}:
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValueError(f"정수가 아닙니다: {value!r}") from None
    if kind in {"REAL", "FLOAT", "NUMERIC", "DECIMAL"}:
        try:
            return float(value)
        except (TypeError, ValueError):
            raise ValueError(f"숫자가 아닙니다: {value!r}") from None
    if kind == "TIME":
        time.fromisoformat(str(value))  # 형식 검증
        return str(value)[:8]
    return str(value)


def add_system_row(db: Session, name: str, values: dict) -> dict:
    table_name = _safe_table_name(db, name)
    columns = _system_columns(db, table_name)
    unknown = [key for key in values if key not in columns]
    if unknown:
        raise ValueError(f"존재하지 않는 컬럼입니다: {', '.join(unknown)}")

    insert_columns = [key for key in values if key in columns]
    params = {f"p{i}": _coerce(str(columns[key]["type"]), values[key]) for i, key in enumerate(insert_columns)}

    # Python 쪽 기본값(created_at 등)은 원시 SQL에서 자동 적용되지 않으므로 직접 채운다.
    for column_name, default_value in _python_defaults(table_name).items():
        if column_name in insert_columns:
            continue
        params[f"p{len(insert_columns)}"] = default_value
        insert_columns.append(column_name)

    if insert_columns:
        sql = (
            f'INSERT INTO "{table_name}" ({", ".join(f'"{key}"' for key in insert_columns)}) '
            f'VALUES ({", ".join(f":p{i}" for i in range(len(insert_columns)))})'
        )
    else:
        sql = f'INSERT INTO "{table_name}" DEFAULT VALUES'

    try:
        db.execute(text(sql), params)
        db.commit()
    except Exception as error:  # noqa: BLE001 - SQLite 제약 위반을 그대로 전달
        db.rollback()
        raise ValueError(f"행 추가 실패: {error}") from error

    if table_name == "child_rows" and values.get("child_db_id") is not None:
        _recompute_child_db(db, values["child_db_id"])
    return {"ok": True}


def update_system_cell(db: Session, name: str, rowid: int, column: str, value) -> dict:
    table_name = _safe_table_name(db, name)
    columns = _system_columns(db, table_name)
    if column not in columns:
        raise ValueError(f"존재하지 않는 컬럼입니다: {column}")

    child_db_id = None
    if table_name == "child_rows":
        found = db.execute(
            text('SELECT "child_db_id" FROM "child_rows" WHERE rowid = :rowid'), {"rowid": rowid}
        ).first()
        if found is None:
            raise ValueError("행을 찾을 수 없습니다")
        child_db_id = found[0]

    try:
        db.execute(
            text(f'UPDATE "{table_name}" SET "{column}" = :value WHERE rowid = :rowid'),
            {"value": _coerce(str(columns[column]["type"]), value), "rowid": rowid},
        )
        db.commit()
    except ValueError:
        db.rollback()
        raise
    except Exception as error:  # noqa: BLE001
        db.rollback()
        raise ValueError(f"셀 수정 실패: {error}") from error

    if child_db_id is not None:
        _recompute_child_db(db, child_db_id)
    return {"ok": True}


def delete_system_row(db: Session, name: str, rowid: int) -> None:
    table_name = _safe_table_name(db, name)
    child_db_id = None
    if table_name == "child_rows":
        found = db.execute(
            text('SELECT "child_db_id" FROM "child_rows" WHERE rowid = :rowid'), {"rowid": rowid}
        ).first()
        if found is not None:
            child_db_id = found[0]
    try:
        db.execute(text(f'DELETE FROM "{table_name}" WHERE rowid = :rowid'), {"rowid": rowid})
        db.commit()
    except Exception as error:  # noqa: BLE001
        db.rollback()
        raise ValueError(f"행 삭제 실패: {error}") from error

    if child_db_id is not None:
        _recompute_child_db(db, child_db_id)


def _recompute_child_db(db: Session, child_db_id: int) -> None:
    """시스템 테이블 편집으로 child_rows가 바뀌어도 메인 완료 규칙을 유지한다."""
    from . import roadmap  # 순환 임포트 방지

    roadmap.recompute_parent(db, child_db_id)
