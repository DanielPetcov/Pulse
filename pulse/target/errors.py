class TargetNotFoundError(Exception):
    def __init__(self, target_id: int) -> None:
        super().__init__(f"Target {target_id} not found")


class DuplicateTargetError(Exception):
    def __init__(self, url: str) -> None:
        super().__init__(f"A target with URL {url} already exists")
