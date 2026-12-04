from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings

engine = create_engine(
    f"sqlite:///{settings.db_path}",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def migrate() -> None:
    """기존 DB에 시간 범위 컬럼이 없으면 추가한다."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        if "study_logs" in tables:
            columns = {column["name"] for column in inspector.get_columns("study_logs")}
            if "start_time" not in columns:
                connection.execute(text("ALTER TABLE study_logs ADD COLUMN start_time TIME"))
            if "end_time" not in columns:
                connection.execute(text("ALTER TABLE study_logs ADD COLUMN end_time TIME"))
            if "roadmap_task_id" not in columns:
                connection.execute(text("ALTER TABLE study_logs ADD COLUMN roadmap_task_id INTEGER REFERENCES roadmap_tasks(id)"))
            if "child_row_id" not in columns:
                connection.execute(text("ALTER TABLE study_logs ADD COLUMN child_row_id INTEGER REFERENCES child_rows(id)"))
            if "study_plan_id" not in columns:
                connection.execute(text("ALTER TABLE study_logs ADD COLUMN study_plan_id INTEGER REFERENCES study_plans(id)"))
            if "problem_solving_plan_id" not in columns:
                connection.execute(text("ALTER TABLE study_logs ADD COLUMN problem_solving_plan_id INTEGER REFERENCES problem_solving_plans(id)"))

def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    migrate()


def get_db():
    with SessionLocal() as db:
        yield db
