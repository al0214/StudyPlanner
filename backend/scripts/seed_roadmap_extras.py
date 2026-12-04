"""이전 수동 시드 스크립트는 DATABASE 폴더 가져오기로 대체되었다.

기존 호출과의 호환을 위해 같은 동작(통합 로드맵 + 자식 DB 가져오기)을 실행한다.
    poetry run python -m backend.scripts.seed_roadmap_extras
"""

from backend.scripts.import_database_folder import run


if __name__ == "__main__":
    run()
