"""Exception type for JSON-LD / JSON schema validation errors."""
from typing import Optional


class ValidationError(Exception):
    """Raised when JSON-LD or schema validation fails.

    Use for programmatic validation; the CLI in src.cli reports errors via
    stderr and exit code instead of raising.
    """

    def __init__(self, message: str, path: Optional[str] = None):
        """Store error message and optional path.

        Args:
            message: Human-readable error description.
            path: Optional path into the payload (e.g. "@graph[0]").
        """
        self.message = message
        self.path = path
        super().__init__(message)

    def __str__(self) -> str:
        """Return a string like 'ValidationError at @graph[0]: ...' or just the message."""
        if self.path:
            return f"ValidationError at {self.path}: {self.message}"
        return self.message
