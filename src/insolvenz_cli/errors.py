"""Fehlerklassen mit genau einem Exit-Code je Klasse."""

from __future__ import annotations


class ToolError(Exception):
    """Basisfehler mit Exit-Code und optionalem nächsten Schritt."""

    exit_code = 3

    def __init__(self, message: str, hinweis: str | None = None):
        super().__init__(message)
        self.message = message
        self.hinweis = hinweis


class UsageError(ToolError):
    exit_code = 2


class NotFoundError(ToolError):
    exit_code = 1


class NetworkError(ToolError):
    exit_code = 3


class ForbiddenError(ToolError):
    exit_code = 4
