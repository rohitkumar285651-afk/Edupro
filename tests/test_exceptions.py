"""
Unit tests for edupro.exceptions
"""

from edupro.exceptions import (
    ConfigurationError,
    DataIntegrityError,
    EduProError,
    HashMismatchError,
    MetricComputationError,
)


def test_exception_hierarchy():
    assert issubclass(ConfigurationError, EduProError)
    assert issubclass(DataIntegrityError, EduProError)
    assert issubclass(HashMismatchError, DataIntegrityError)
    assert issubclass(MetricComputationError, EduProError)

    err = HashMismatchError("Hash mismatch test")
    assert str(err) == "Hash mismatch test"
    assert isinstance(err, EduProError)
