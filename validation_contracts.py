"""Shared validation contracts for the numerical safety benchmark.

The limits are defensive input bounds for a synthetic research benchmark. They
are not physical or operational safety limits.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

MAX_OBJECTS = 100_000
MAX_FORECAST_STEPS = 100_000
MAX_ABS_COORDINATE_M = 1e308
MAX_TIME_SECONDS = 1_000_000.0
MAX_SPEED_MPS = 100_000.0
MAX_ACCELERATION_MPS2 = 100_000.0
MAX_RADIUS_M = 1e308
MAX_COVARIANCE_VALUE = 1e308


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    field: str
    message: str
    value: Any = None


class SafetyValidationError(ValueError):
    """ValueError-compatible validation failure with machine-readable context."""

    def __init__(self, code: str, field: str, message: str, value: Any = None) -> None:
        self.issue = ValidationIssue(code, field, message, value)
        # Keep the established human-readable ValueError text stable; callers
        # needing machine-readable details use ``error.issue``.
        super().__init__(message)


class ShapeValidationError(SafetyValidationError):
    pass


class NumericValidationError(SafetyValidationError):
    pass


def shape_error(field: str, message: str, value: Any = None) -> ShapeValidationError:
    return ShapeValidationError("INVALID_SHAPE", field, message, value)


def numeric_error(field: str, message: str, value: Any = None) -> NumericValidationError:
    return NumericValidationError("INVALID_NUMERIC_VALUE", field, message, value)
