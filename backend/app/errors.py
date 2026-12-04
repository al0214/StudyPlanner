class NotFoundError(Exception):
    """조회 대상이 없을 때 발생하는 도메인 예외."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ConflictError(Exception):
    """이름 중복 등 충돌이 있을 때 발생하는 도메인 예외."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)
