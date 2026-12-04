from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from .. import db_schemas, schemas
from ..database import get_db
from ..services import db_admin

router = APIRouter(prefix="/api/db", tags=["db"])


@router.get("/tables", response_model=list[db_schemas.DbTableOut])
def list_tables(db: Session = Depends(get_db)):
    return [db_admin.table_out(table) for table in db_admin.list_tables(db)]


@router.post("/tables", response_model=db_schemas.DbTableOut, status_code=status.HTTP_201_CREATED)
def create_table(payload: db_schemas.DbTableCreate, db: Session = Depends(get_db)):
    return db_admin.create_table(db, payload)


@router.get("/tables/{table_id}", response_model=db_schemas.DbTableOut)
def get_table(table_id: int, db: Session = Depends(get_db)):
    return db_admin.table_out(db_admin.get_table(db, table_id))


@router.patch("/tables/{table_id}", response_model=db_schemas.DbTableOut)
def rename_table(table_id: int, payload: db_schemas.DbTableRename, db: Session = Depends(get_db)):
    return db_admin.rename_table(db, table_id, payload.name)


@router.delete("/tables/{table_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_table(table_id: int, db: Session = Depends(get_db)):
    db_admin.delete_table(db, table_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/tables/{table_id}/columns", response_model=db_schemas.DbTableOut)
def add_column(table_id: int, payload: db_schemas.DbColumnCreate, db: Session = Depends(get_db)):
    return db_admin.add_column(db, table_id, payload)


@router.patch("/tables/{table_id}/columns/{column_id}", response_model=db_schemas.DbTableOut)
def rename_column(table_id: int, column_id: int, payload: db_schemas.DbColumnUpdate, db: Session = Depends(get_db)):
    return db_admin.rename_column(db, table_id, column_id, payload.name)


@router.delete("/tables/{table_id}/columns/{column_id}", response_model=db_schemas.DbTableOut)
def delete_column(table_id: int, column_id: int, db: Session = Depends(get_db)):
    return db_admin.delete_column(db, table_id, column_id)


@router.get("/tables/{table_id}/rows", response_model=list[db_schemas.DbRowOut])
def list_rows(table_id: int, db: Session = Depends(get_db)):
    return db_admin.list_rows(db, table_id)


@router.post("/tables/{table_id}/rows", response_model=db_schemas.DbRowOut, status_code=status.HTTP_201_CREATED)
def create_row(table_id: int, payload: db_schemas.DbRowIn, db: Session = Depends(get_db)):
    return db_admin.create_row(db, table_id, payload)


@router.patch("/tables/{table_id}/rows/{row_id}", response_model=db_schemas.DbRowOut)
def update_row(table_id: int, row_id: int, payload: db_schemas.DbRowIn, db: Session = Depends(get_db)):
    return db_admin.update_row(db, table_id, row_id, payload)


@router.delete("/tables/{table_id}/rows/{row_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_row(table_id: int, row_id: int, db: Session = Depends(get_db)):
    db_admin.delete_row(db, table_id, row_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/system/tables")
def list_system_tables(db: Session = Depends(get_db)):
    return db_admin.list_system_tables(db)


@router.get("/system/tables/{name}")
def get_system_table(name: str, limit: int = 200, db: Session = Depends(get_db)):
    return db_admin.get_system_table(db, name, limit=limit)


@router.post("/system/tables/{name}/rows", status_code=status.HTTP_201_CREATED)
def add_system_row(name: str, payload: schemas.SystemRowIn, db: Session = Depends(get_db)):
    return db_admin.add_system_row(db, name, payload.values)


@router.patch("/system/tables/{name}/rows/{rowid}")
def update_system_cell(
    name: str, rowid: int, payload: schemas.SystemCellIn, db: Session = Depends(get_db)
):
    return db_admin.update_system_cell(db, name, rowid, payload.column, payload.value)


@router.delete("/system/tables/{name}/rows/{rowid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_system_row(name: str, rowid: int, db: Session = Depends(get_db)):
    db_admin.delete_system_row(db, name, rowid)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
