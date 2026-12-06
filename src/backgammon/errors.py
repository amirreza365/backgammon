"""Application-specific exceptions."""


class BackgammonError(Exception):
    """Base class for expected application errors."""


class ConfigurationError(BackgammonError):
    """Raised when application configuration is invalid."""
