from __future__ import annotations

import numpy as np
import pytest
from hypothesis import given, strategies as st

from production_pipeline import DynamicsBounds, validate_model_bounds
from realtime_reachability import batch_reachability, broad_phase_grid
from validation_contracts import NumericValidationError, ShapeValidationError


@given(st.integers(min_value=1, max_value=8))
def test_valid_small_model_bounds_are_accepted(count: int) -> None:
    validate_model_bounds(
        DynamicsBounds(np.full(count, 25.0), np.full(count, 5.0)), count
    )


def test_model_bound_overflow_is_structured() -> None:
    with pytest.raises(NumericValidationError) as caught:
        validate_model_bounds(
            DynamicsBounds(np.array([100_001.0]), np.array([5.0])), 1
        )
    assert caught.value.issue.code == "INVALID_NUMERIC_VALUE"
    assert caught.value.issue.field == "max_speed_mps"


def test_reachability_radius_overflow_is_structured() -> None:
    with pytest.raises(NumericValidationError) as caught:
        batch_reachability(
            np.array([[0.0, 0.0]]),
            np.zeros((1, 2)),
            np.tile(np.eye(2), (1, 1, 1)),
            np.array([0.0]),
            np.array([5.0]),
            object_radius_m=float("inf"),
        )
    assert caught.value.issue.field == "object_radius_m"


def test_reachability_shape_error_is_structured() -> None:
    with pytest.raises(ShapeValidationError) as caught:
        batch_reachability(
            np.zeros((1, 3)),
            np.zeros((1, 3)),
            np.tile(np.eye(2), (1, 1, 1)),
            np.array([0.0]),
            np.array([5.0]),
        )
    assert caught.value.issue.code == "INVALID_SHAPE"


def test_grid_rejects_excessive_radius() -> None:
    with pytest.raises(NumericValidationError):
        broad_phase_grid(
            np.zeros((1, 1, 2)),
            np.array([[1.0]]),
            cell_size=float("inf"),
        )
