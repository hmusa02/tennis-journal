"""What can go wrong in a service. main.py turns these into HTTP responses."""


class NotFoundError(Exception):
    """The row does not exist or belongs to another user."""


class ConflictError(Exception):
    """The change clashes with existing data."""


class DailyLimitError(Exception):
    """The user has asked as many questions today as they may."""


class AskNotConfiguredError(Exception):
    """The server has no API key for the questions about the journal."""


class UnknownIdError(Exception):
    """A request body refers to a row that does not exist or belongs to another user."""

    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field
