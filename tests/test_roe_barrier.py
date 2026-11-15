"""Tests for Relative Orbital Elements (ROE) representations and passive safety barrier."""

import math
import numpy as np
import pytest

from aegis_orbit.shields import (
    ControlBarrierShield,
    cartesian_to_roe,
    roe_control_matrix,
    roe_barrier_constraint,
)


def test_cartesian_to_roe_zero_state():
    x_zero = np.zeros(6)
    sma = 7000e3
    n = 0.001
    roe = cartesian_to_roe(x_zero, sma, n)
    assert np.allclose(roe, np.zeros(6), atol=1e-12)


def test_cartesian_to_roe_along_track_offset():
    # 500 meters along-track
    x_rel = np.array([0.0, 500.0, 0.0, 0.0, 0.0, 0.0])
    sma = 7000e3
    n = 0.001
    roe = cartesian_to_roe(x_rel, sma, n)

    # delta_lambda should be 500 / 7e6
    expected_lambda = 500.0 / 7000e3
    assert math.isclose(roe[1], expected_lambda, rel_tol=1e-9)
    assert math.isclose(roe[0], 0.0, abs_tol=1e-12)


def test_roe_control_matrix_structure():
    sma = 7000e3
    n = 0.001
    g = roe_control_matrix(sma, n, u_arg_lat=0.0)

    # d(delta_a)/dt = 2 / (n * a) * u_t
    na = n * sma
    assert math.isclose(g[0, 1], 2.0 / na, rel_tol=1e-9)
    assert math.isclose(g[0, 0], 0.0, abs_tol=1e-12)
    assert math.isclose(g[0, 2], 0.0, abs_tol=1e-12)


def test_roe_barrier_resolves_control_authority_infeasibility():
    """Verify that under u_max = 1e-4 m/s^2, the ROE barrier is feasible."""
    sma = 7000e3
    n = math.sqrt(3.986004418e14 / (sma ** 3))
    u_max = 1e-4

    # Relative state with 35m radial and 10m normal offset, closing at 0.05 m/s
    x_rel = np.array([35.0, 10.0, 5.0, -0.05, 0.0, 0.0])
    d_safe = 40.0

    h_val, a_cbf, b_cbf = roe_barrier_constraint(
        x_rel, sma_m=sma, mean_motion=n, d_safe=d_safe, gamma=1e-4
    )

    box_support = u_max * np.sum(np.abs(a_cbf))
    # Minimum attainable a.u in the box is -box_support
    # Feasibility is -box_support <= b_cbf
    assert -box_support <= b_cbf, f"ROE barrier should be feasible: -{box_support} <= {b_cbf}"


def test_cbf_shield_with_roe_barrier_filter():
    shield = ControlBarrierShield(
        d_safe=40.0,
        u_max=1e-4,
        barrier_type="roe",
        gamma=1e-4,
        allow_unvalidated_d_safe=True,
    )

    state = np.zeros(12)
    # Sat at [45, 0, 10], Debris at [0, 0, 0], closing velocity
    state[0:3] = [45.0, 0.0, 10.0]
    state[3:6] = [-0.02, 0.0, 0.0]

    # Nominal action proposing to thrust toward debris
    u_nom = np.array([-1e-4, 0.0, 0.0])

    u_safe, overridden, feasible = shield.filter_action(state, u_nom)

    assert feasible is True
    assert np.all(np.abs(u_safe) <= 1e-4 + 1e-12)
