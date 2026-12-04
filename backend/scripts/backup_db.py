"""SQLite 백업 유틸리티.

사용 예:
    poetry run python -m backend.scripts.backup_db
"""

from datetime import datetime
from pathlib import Path
import shutil

from backend.app.config import settings


def backup(db_path: Path | None = None) -> Path | None:
    source = Path(db_path or settings.db_path)
    if not source.exists():
        print(f"백업할 DB가 없습니다: {source}")
        return None

    latest = source.parent / f"{source.name}.bak"
    shutil.copy2(source, latest)

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    archive_dir = source.parent / "backups"
    archive_dir.mkdir(exist_ok=True)
    archive = archive_dir / f"{source.stem}-{stamp}{source.suffix}"
    shutil.copy2(source, archive)

    print(f"백업 완료: {latest}")
    print(f"보관본: {archive}")
    return latest


if __name__ == "__main__":
    backup()
