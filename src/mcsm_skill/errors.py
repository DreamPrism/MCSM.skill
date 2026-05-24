from __future__ import annotations


class McsmError(Exception):
    """Base user-facing error."""


class ConfigError(McsmError):
    """Configuration is missing or invalid."""


class ApiError(McsmError):
    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        http_status: int | None = None,
        method: str | None = None,
        path: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.http_status = http_status
        self.method = method
        self.path = path
