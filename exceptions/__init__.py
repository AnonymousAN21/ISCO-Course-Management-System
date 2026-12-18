"""Paket eksepsi kustom ISCO."""

from .custom_exceptions import (
    AlreadyEnrolledError,
    CourseFullError,
    CreditLimitError,
    DataInUseError,
    DataNotFoundError,
    DuplicateDataError,
    EnrollmentError,
    InvalidDataError,
    InvalidGradeError,
    InvalidNIDNError,
    InvalidNIMError,
    IscoError,
    StorageError,
    ValidationError,
)

__all__ = [
    "AlreadyEnrolledError",
    "CourseFullError",
    "CreditLimitError",
    "DataInUseError",
    "DataNotFoundError",
    "DuplicateDataError",
    "EnrollmentError",
    "InvalidDataError",
    "InvalidGradeError",
    "InvalidNIDNError",
    "InvalidNIMError",
    "IscoError",
    "StorageError",
    "ValidationError",
]
