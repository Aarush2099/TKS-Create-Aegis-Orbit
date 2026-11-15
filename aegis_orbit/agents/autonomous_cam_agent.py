"""Autonomous Satellite Conjunction Management Agent.

Processes operational Conjunction Data Messages (CDMs), evaluates collision
risk against operator safety thresholds, computes fuel-minimal impulsive and
continuous low-thrust avoidance maneuvers, and verifies post-maneuver passive
safety using Relative Orbital Elements (ROE).
"""

from dataclasses import dataclass
import math
from typing import Dict, List, Optional, Tuple
import numpy as np

from aegis_orbit.envs.cw_relative_dynamics import cw_state_transition
from aegis_orbit.shields.roe_barrier import cartesian_to_roe
from ledger.cam import (
    evaluate_event_cam,
    estimate_collision_risk_2d,
    keplerian_mean_motion,
    solve_optimal_cam,
    solve_tangential_cam,
    DEFAULT_LOW_THRUST_MAX_MPS2,
)


@dataclass(frozen=True)
class ConjunctionDecision:
    """Action recommendation and telemetry for an evaluated conjunction event."""
    event_id: str
    satellite_id: str
    decision: str  # "MANEUVER" or "MONITOR"
    nominal_miss_distance_m: float
    nominal_risk_log10: Optional[float]
    time_to_tca_days: float
    target_clearance_m: float
    delta_v_mps: np.ndarray
    delta_v_norm_mps: float
    burn_duration_s: float
    post_miss_distance_m: float
    post_risk_log10: Optional[float]
    passive_roe_clearance_m: float
    fuel_cost_m_s: float


class AutonomousCAMAgent:
    """Autonomous guidance agent for multi-day orbital conjunction management."""

    def __init__(
        self,
        risk_threshold_log10: float = -4.0,  # Standard operational threshold: Pc >= 1e-4
        distance_threshold_m: float = 1000.0,
        target_clearance_m: float = 2000.0,
        u_max_mps2: float = DEFAULT_LOW_THRUST_MAX_MPS2,
        hard_body_radius_m: float = 10.0,
    ) -> None:
        self.risk_threshold_log10 = float(risk_threshold_log10)
        self.distance_threshold_m = float(distance_threshold_m)
        self.target_clearance_m = float(target_clearance_m)
        self.u_max_mps2 = float(u_max_mps2)
        self.hard_body_radius_m = float(hard_body_radius_m)

    def evaluate_conjunction(self, event_state: Dict) -> ConjunctionDecision:
        """Process one incoming CDM and decide whether and how to maneuver.

        Args:
            event_state: Dictionary containing:
                - event_id: str
                - satellite_id: str
                - time_to_tca_days: float
                - relative_position_m: list of 3 floats [r_R, r_T, r_N]
                - sma_m: float (reference orbit semi-major axis)
                - nominal_risk_log10: float (optional)
                - sigma_r_m: float (optional)
                - sigma_t_m: float (optional)

        Returns:
            ConjunctionDecision containing maneuver recommendations and telemetry.
        """
        event_id = str(event_state["event_id"])
        satellite_id = str(event_state["satellite_id"])
        t_days = float(event_state["time_to_tca_days"])
        t_s = t_days * 86400.0
        r_nom = np.asarray(event_state["relative_position_m"], dtype=np.float64)
        nom_miss = float(np.linalg.norm(r_nom))
        sma_m = float(event_state["sma_m"])
        n = keplerian_mean_motion(sma_m)

        nom_risk = event_state.get("nominal_risk_log10")
        if nom_risk is None and event_state.get("sigma_r_m") and event_state.get("sigma_t_m"):
            nom_risk = estimate_collision_risk_2d(
                r_nom,
                float(event_state["sigma_r_m"]),
                float(event_state["sigma_t_m"]),
                hard_body_radius_m=self.hard_body_radius_m,
            )

        # Maneuver trigger: high collision probability OR violation of distance threshold
        risk_exceeded = nom_risk is not None and nom_risk >= self.risk_threshold_log10
        dist_violated = nom_miss < self.distance_threshold_m
        should_maneuver = risk_exceeded or dist_violated

        if not should_maneuver:
            # Passive monitoring: no burn required
            roe = cartesian_to_roe(np.concatenate([r_nom, np.zeros(3)]), sma_m, n)
            roe_clearance = sma_m * math.sqrt(roe[2]**2 + roe[3]**2 + roe[4]**2 + roe[5]**2)
            return ConjunctionDecision(
                event_id=event_id,
                satellite_id=satellite_id,
                decision="MONITOR",
                nominal_miss_distance_m=nom_miss,
                nominal_risk_log10=nom_risk,
                time_to_tca_days=t_days,
                target_clearance_m=self.target_clearance_m,
                delta_v_mps=np.zeros(3, dtype=np.float64),
                delta_v_norm_mps=0.0,
                burn_duration_s=0.0,
                post_miss_distance_m=nom_miss,
                post_risk_log10=nom_risk,
                passive_roe_clearance_m=roe_clearance,
                fuel_cost_m_s=0.0,
            )

        # Solve for fuel-minimal maneuver achieving target clearance
        phi = cw_state_transition(n, t_s)
        phi_rv = phi[:3, 3:]
        dv_opt, r_post = solve_optimal_cam(r_nom, phi_rv, self.target_clearance_m)
        dv_norm = float(np.linalg.norm(dv_opt))
        post_miss = float(np.linalg.norm(r_post))
        burn_s = dv_norm / self.u_max_mps2

        # Post-maneuver risk estimate
        post_risk = None
        if event_state.get("sigma_r_m") and event_state.get("sigma_t_m"):
            post_risk = estimate_collision_risk_2d(
                r_post,
                float(event_state["sigma_r_m"]),
                float(event_state["sigma_t_m"]),
                hard_body_radius_m=self.hard_body_radius_m,
            )

        # Compute post-maneuver ROE passive separation
        roe = cartesian_to_roe(np.concatenate([r_post, np.zeros(3)]), sma_m, n)
        roe_clearance = sma_m * math.sqrt(roe[2]**2 + roe[3]**2 + roe[4]**2 + roe[5]**2)

        return ConjunctionDecision(
            event_id=event_id,
            satellite_id=satellite_id,
            decision="MANEUVER",
            nominal_miss_distance_m=nom_miss,
            nominal_risk_log10=nom_risk,
            time_to_tca_days=t_days,
            target_clearance_m=self.target_clearance_m,
            delta_v_mps=dv_opt,
            delta_v_norm_mps=dv_norm,
            burn_duration_s=burn_s,
            post_miss_distance_m=post_miss,
            post_risk_log10=post_risk,
            passive_roe_clearance_m=roe_clearance,
            fuel_cost_m_s=dv_norm,
        )

    def process_conjunction_batch(self, events: List[Dict]) -> List[ConjunctionDecision]:
        """Evaluate a batch of conjunction events and return decisions."""
        return [self.evaluate_conjunction(ev) for ev in events]
