"""Collision Avoidance Maneuver (CAM) analytics and solver.

Computes fuel-minimal impulsive and continuous low-thrust maneuvers to deflect
conjunction events outside configured safety spheres at Time of Closest
Approach (TCA), using Clohessy-Wiltshire state transitions.
"""

from dataclasses import dataclass
import math
from typing import Optional, Tuple
import numpy as np

from aegis_orbit.envs.cw_relative_dynamics import cw_state_transition

STANDARD_GRAVITATIONAL_PARAMETER_EARTH = 3.986004418e14  # m^3 / s^2
DEFAULT_LOW_THRUST_MAX_MPS2 = 1e-4  # 0.1 mm / s^2


@dataclass(frozen=True)
class CAMSolution:
    """Evaluation result for an avoidance maneuver."""
    event_id: str
    satellite_id: str
    time_to_tca_days: float
    time_to_tca_s: float
    nominal_miss_distance_m: float
    target_clearance_m: float
    delta_v_tangential_mps: float
    delta_v_optimal_mps: np.ndarray
    delta_v_optimal_norm_mps: float
    post_miss_distance_tangential_m: float
    post_miss_distance_optimal_m: float
    low_thrust_burn_s: float
    low_thrust_duty_cycle: float
    nominal_collision_risk_log10: Optional[float]
    post_collision_risk_log10: Optional[float]


def keplerian_mean_motion(sma_m: float, mu: float = STANDARD_GRAVITATIONAL_PARAMETER_EARTH) -> float:
    """Calculate Keplerian mean motion in rad/s from semi-major axis in meters."""
    if sma_m <= 0.0 or not math.isfinite(sma_m):
        raise ValueError(f"sma_m must be a positive finite number, got {sma_m}")
    return float(math.sqrt(mu / (sma_m ** 3)))


def solve_tangential_cam(
    r_nom: np.ndarray,
    phi_rv: np.ndarray,
    d_safe: float,
) -> float:
    """Calculate the minimal signed tangential impulse dv_T to achieve ||r(TCA)|| >= d_safe.

    Args:
        r_nom: 3-element nominal relative position vector at TCA [r_R, r_T, r_N] in meters.
        phi_rv: 3x3 upper-right submatrix of the CW transition matrix mapping velocity
                impulses at maneuver time to position displacements at TCA.
        d_safe: Target clearance distance in meters.

    Returns:
        Minimal signed delta_v in meters/second along the tangential (in-track) axis.
    """
    r_nom = np.asarray(r_nom, dtype=np.float64)
    nom_norm = float(np.linalg.norm(r_nom))
    if nom_norm >= d_safe:
        return 0.0

    m_t = phi_rv[:, 1]
    a = float(np.dot(m_t, m_t))
    if a <= 1e-20:
        raise ValueError("Tangential sensitivity is degenerate (zero magnitude)")

    b = float(2.0 * np.dot(r_nom, m_t))
    c = float(np.dot(r_nom, r_nom) - d_safe ** 2)

    disc = b ** 2 - 4.0 * a * c
    if disc < 0.0:
        raise ValueError(f"Target clearance {d_safe}m is unreachable via pure tangential impulse")

    sqrt_disc = math.sqrt(disc)
    dv1 = (-b + sqrt_disc) / (2.0 * a)
    dv2 = (-b - sqrt_disc) / (2.0 * a)

    # Return the root with the smaller absolute magnitude
    return dv1 if abs(dv1) <= abs(dv2) else dv2


def solve_optimal_cam(
    r_nom: np.ndarray,
    phi_rv: np.ndarray,
    d_safe: float,
    max_bisection_steps: int = 100,
    tol: float = 1e-12,
) -> Tuple[np.ndarray, np.ndarray]:
    """Calculate the Euclidean-norm-minimal impulse dv to achieve ||r_nom + phi_rv @ dv|| = d_safe.

    Solves the KKT condition via monotone scalar bisection in the dual multiplier space:
        min ||dv||^2 subject to ||r_nom + phi_rv @ dv||^2 >= d_safe^2

    Args:
        r_nom: 3-element nominal relative position vector at TCA in meters.
        phi_rv: 3x3 CW sensitivity matrix.
        d_safe: Target clearance distance in meters.
        max_bisection_steps: Maximum iterations for bisection.
        tol: Convergence tolerance for bisection.

    Returns:
        (dv_optimal, r_post_optimal): 3-vector impulse in m/s, and post-maneuver position at TCA.
    """
    r_nom = np.asarray(r_nom, dtype=np.float64)
    nom_norm = float(np.linalg.norm(r_nom))
    if nom_norm >= d_safe:
        return np.zeros(3, dtype=np.float64), r_nom.copy()

    # Gram matrix W = phi_rv @ phi_rv^T (symmetric positive semidefinite)
    w_mat = phi_rv @ phi_rv.T
    eigvals, v_mat = np.linalg.eigh(w_mat)
    eigvals = np.maximum(eigvals, 1e-18)
    w_vec = v_mat.T @ r_nom

    lam_upper = 1.0 / float(eigvals[-1])

    def displacement_norm_sq(lam: float) -> float:
        denom = 1.0 - lam * eigvals
        return float(np.sum((w_vec / denom) ** 2))

    low = 0.0
    high = lam_upper * (1.0 - 1e-12)

    for _ in range(max_bisection_steps):
        mid = 0.5 * (low + high)
        if displacement_norm_sq(mid) < d_safe ** 2:
            low = mid
        else:
            high = mid
        if (high - low) / lam_upper < tol:
            break

    lam_opt = 0.5 * (low + high)
    r_new = v_mat @ (w_vec / (1.0 - lam_opt * eigvals))
    dv = lam_opt * (phi_rv.T @ r_new)

    return dv, r_new


def low_thrust_burn_duration(
    delta_v_mps: float,
    u_max_mps2: float = DEFAULT_LOW_THRUST_MAX_MPS2,
) -> float:
    """Calculate continuous low-thrust burn time in seconds required for delta_v."""
    if u_max_mps2 <= 0.0:
        raise ValueError(f"u_max_mps2 must be strictly positive, got {u_max_mps2}")
    return abs(delta_v_mps) / u_max_mps2


def estimate_collision_risk_2d(
    r_vec: np.ndarray,
    sigma_r: float,
    sigma_t: float,
    hard_body_radius_m: float = 10.0,
) -> float:
    """Estimate log10 of 2D collision probability using maximum covariance envelope.

    Args:
        r_vec: Relative position 3-vector at TCA in meters.
        sigma_r: Radial standard deviation in meters.
        sigma_t: Along-track standard deviation in meters.
        hard_body_radius_m: Combined physical collision radius in meters.

    Returns:
        log10(P_c) capped at [-30.0, 0.0].
    """
    sigma_r = max(float(sigma_r), 1e-3)
    sigma_t = max(float(sigma_t), 1e-3)
    r_r = float(r_vec[0])
    r_t = float(r_vec[1])

    # Mahalanobis distance squared in the RT projection
    mahalanobis_sq = (r_r / sigma_r) ** 2 + (r_t / sigma_t) ** 2
    hbr_area = math.pi * (hard_body_radius_m ** 2)
    cov_det = 2.0 * math.pi * sigma_r * sigma_t

    p_c = (hbr_area / cov_det) * math.exp(-0.5 * mahalanobis_sq)
    p_c = min(max(p_c, 1e-30), 1.0)
    return math.log10(p_c)


def evaluate_event_cam(
    event_id: str,
    satellite_id: str,
    time_to_tca_days: float,
    r_nom: np.ndarray,
    sma_m: float,
    d_safe: float = 1000.0,
    u_max_mps2: float = DEFAULT_LOW_THRUST_MAX_MPS2,
    nominal_risk_log10: Optional[float] = None,
    sigma_r: Optional[float] = None,
    sigma_t: Optional[float] = None,
) -> CAMSolution:
    """Evaluate full CAM metrics for an encounter."""
    time_to_tca_s = time_to_tca_days * 86400.0
    n = keplerian_mean_motion(sma_m)
    phi = cw_state_transition(n, time_to_tca_s)
    phi_rv = phi[:3, 3:]

    r_nom = np.asarray(r_nom, dtype=np.float64)
    nom_miss = float(np.linalg.norm(r_nom))

    # Tangential CAM
    dv_t = solve_tangential_cam(r_nom, phi_rv, d_safe)
    r_post_t = r_nom + phi_rv[:, 1] * dv_t
    post_miss_t = float(np.linalg.norm(r_post_t))

    # Optimal 3D CAM
    dv_opt, r_post_opt = solve_optimal_cam(r_nom, phi_rv, d_safe)
    dv_opt_norm = float(np.linalg.norm(dv_opt))
    post_miss_opt = float(np.linalg.norm(r_post_opt))

    # Low thrust metrics
    burn_s = low_thrust_burn_duration(dv_opt_norm, u_max_mps2)
    duty_cycle = burn_s / time_to_tca_s if time_to_tca_s > 0.0 else 1.0

    # Risk metrics
    post_risk_log10 = None
    if sigma_r is not None and sigma_t is not None:
        post_risk_log10 = estimate_collision_risk_2d(r_post_opt, sigma_r, sigma_t)

    return CAMSolution(
        event_id=str(event_id),
        satellite_id=str(satellite_id),
        time_to_tca_days=float(time_to_tca_days),
        time_to_tca_s=float(time_to_tca_s),
        nominal_miss_distance_m=nom_miss,
        target_clearance_m=float(d_safe),
        delta_v_tangential_mps=dv_t,
        delta_v_optimal_mps=dv_opt,
        delta_v_optimal_norm_mps=dv_opt_norm,
        post_miss_distance_tangential_m=post_miss_t,
        post_miss_distance_optimal_m=post_miss_opt,
        low_thrust_burn_s=burn_s,
        low_thrust_duty_cycle=duty_cycle,
        nominal_collision_risk_log10=nominal_risk_log10,
        post_collision_risk_log10=post_risk_log10,
    )
