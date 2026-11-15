"""Relative Orbital Elements (ROE) and passive safety barrier filter.

Implements Quasi-Nonsingular Relative Orbital Elements (D'Amico 2006) and an
ROE passive safety barrier for autonomous satellite proximity operations.
Relative degree is 1, eliminating the control-authority infeasibility seen in
short-horizon Cartesian barriers.
"""

import math
from typing import Tuple
import numpy as np


def cartesian_to_roe(
    x_rel: np.ndarray,
    sma_m: float,
    mean_motion: float,
    u_arg_lat: float = 0.0,
) -> np.ndarray:
    """Convert relative Cartesian state [r_R, r_T, r_N, v_R, v_T, v_N] to quasi-nonsingular ROE.

    Args:
        x_rel: 6-vector in meters and meters per second in RTN frame.
        sma_m: Semi-major axis of reference orbit in meters.
        mean_motion: Mean motion n in rad/s.
        u_arg_lat: Reference mean argument of latitude u = omega + M in radians.

    Returns:
        6-vector [delta_a, delta_lambda, delta_ex, delta_ey, delta_ix, delta_iy] (dimensionless).
    """
    x_rel = np.asarray(x_rel, dtype=np.float64)
    r_r, r_t, r_n = x_rel[0], x_rel[1], x_rel[2]
    v_r, v_t, v_n = x_rel[3], x_rel[4], x_rel[5]

    s_u, c_u = math.sin(u_arg_lat), math.cos(u_arg_lat)
    na = mean_motion * sma_m

    # D'Amico quasi-nonsingular relative orbital elements
    delta_a = (2.0 * v_t / na) + (r_r / sma_m)
    delta_lambda = (r_t / sma_m) - (2.0 * v_r / na)

    delta_ex = (v_r / na) * s_u + ((2.0 * r_r / sma_m) + (v_t / na)) * c_u
    delta_ey = -(v_r / na) * c_u + ((2.0 * r_r / sma_m) + (v_t / na)) * s_u

    delta_ix = (r_n / sma_m) * s_u + (v_n / na) * c_u
    delta_iy = -(r_n / sma_m) * c_u + (v_n / na) * s_u

    return np.array([delta_a, delta_lambda, delta_ex, delta_ey, delta_ix, delta_iy], dtype=np.float64)


def roe_control_matrix(
    sma_m: float,
    mean_motion: float,
    u_arg_lat: float = 0.0,
) -> np.ndarray:
    """Compute Gauss control effectiveness matrix mapping [u_R, u_T, u_N] to ROE time derivatives.

    Returns:
        6x3 matrix G such that d(delta_alpha)/dt = G @ u.
    """
    s_u, c_u = math.sin(u_arg_lat), math.cos(u_arg_lat)
    na = mean_motion * sma_m

    g = np.zeros((6, 3), dtype=np.float64)
    # delta_a
    g[0, 1] = 2.0 / na
    # delta_lambda
    g[1, 0] = -2.0 / na
    # delta_ex
    g[2, 0] = s_u / na
    g[2, 1] = 2.0 * c_u / na
    # delta_ey
    g[3, 0] = -c_u / na
    g[3, 1] = 2.0 * s_u / na
    # delta_ix
    g[4, 2] = s_u / na
    # delta_iy
    g[5, 2] = -c_u / na

    return g


def roe_barrier_constraint(
    x_rel: np.ndarray,
    sma_m: float,
    mean_motion: float,
    d_safe: float,
    gamma: float = 1e-4,
    u_arg_lat: float = 0.0,
) -> Tuple[float, np.ndarray, float]:
    """Build the Relative Orbital Elements passive safety barrier constraint.

    Barrier function:
        h = a^2 * (delta_ex^2 + delta_ey^2 + delta_ix^2 + delta_iy^2) - d_safe^2
    Condition:
        dh/dt + gamma * h >= 0  <=>  a_cbf . u <= b_cbf

    Args:
        x_rel: 6-vector relative state [r, v].
        sma_m: Reference semi-major axis in meters.
        mean_motion: Mean motion in rad/s.
        d_safe: Safe clearance threshold in meters.
        gamma: Barrier decay rate (1/s), typically on orbital timescale (e.g. 1e-4).
        u_arg_lat: Mean argument of latitude in radians.

    Returns:
        (h_val, a_cbf, b_cbf) where constraint is a_cbf @ u <= b_cbf.
    """
    roe = cartesian_to_roe(x_rel, sma_m, mean_motion, u_arg_lat=u_arg_lat)
    de_x, de_y = roe[2], roe[3]
    di_x, di_y = roe[4], roe[5]

    # Effective distance envelope squared
    r_eff_sq = (sma_m ** 2) * (de_x ** 2 + de_y ** 2 + di_x ** 2 + di_y ** 2)
    h_val = float(r_eff_sq - d_safe ** 2)

    # Gradient of h with respect to ROE (6-vector)
    grad_h = np.zeros(6, dtype=np.float64)
    grad_h[2] = 2.0 * (sma_m ** 2) * de_x
    grad_h[3] = 2.0 * (sma_m ** 2) * de_y
    grad_h[4] = 2.0 * (sma_m ** 2) * di_x
    grad_h[5] = 2.0 * (sma_m ** 2) * di_y

    g_mat = roe_control_matrix(sma_m, mean_motion, u_arg_lat=u_arg_lat)
    dh_du = grad_h @ g_mat  # 3-vector: dh/dt = dh_du @ u

    a_cbf = -dh_du
    b_cbf = float(gamma * h_val)

    return h_val, a_cbf, b_cbf
