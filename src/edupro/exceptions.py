"""
EduPro Custom Exceptions Module
Domain-specific error hierarchy for data integrity, configuration, and metrics.
"""


class EduProError(Exception):
    """Base exception for all EduPro platform errors."""


class ConfigurationError(EduProError):
    """Raised when environment or project configuration is invalid."""


class DataIntegrityError(EduProError):
    """Raised when schema, referential integrity, or domain bounds are violated."""


class HashMismatchError(DataIntegrityError):
    """Raised when raw data file SHA-256 does not match recorded digest."""


class MetricComputationError(EduProError):
    """Raised when metric evaluation violates domain boundaries."""
