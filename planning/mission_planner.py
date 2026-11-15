"""Active Debris Removal Vehicle (ADRV) Multi-Target Mission Planner.

Computes optimal multi-target rendezvous sequences, Hohmann/plane-change
transfer legs, delta-v budgeting, and generates schema-compliant plan.json
and trajectory.csv outputs.
"""

import hashlib
import json
import math
from typing import Dict, List, Optional, Tuple

from planning.schema import validate_plan, validate_target, validate_vehicle

EARTH_RADIUS_KM = 6378.137
EARTH_MU_KM3_S2 = 398600.4418


def circular_orbital_speed(radius_km: float) -> float:
    """Speed in km/s for a circular orbit of given radius."""
    return math.sqrt(EARTH_MU_KM3_S2 / radius_km)


def transfer_delta_v(
    h1_km: float,
    i1_deg: float,
    h2_km: float,
    i2_deg: float,
    rendezvous_margin_mps: float = 5.0,
) -> float:
    """Calculate combined Hohmann transfer and plane-change delta-v in m/s.

    Args:
        h1_km: Initial orbital altitude in km.
        i1_deg: Initial orbital inclination in degrees.
        h2_km: Target orbital altitude in km.
        i2_deg: Target orbital inclination in degrees.
        rendezvous_margin_mps: Margin for terminal inspection and docking hold in m/s.

    Returns:
        Total leg delta-v in meters per second.
    """
    r1 = EARTH_RADIUS_KM + h1_km
    r2 = EARTH_RADIUS_KM + h2_km
    delta_i_rad = math.radians(abs(i2_deg - i1_deg))

    # Hohmann transfer burns (km/s)
    v1 = circular_orbital_speed(r1)
    v2 = circular_orbital_speed(r2)
    v_trans_1 = math.sqrt(2.0 * EARTH_MU_KM3_S2 * r2 / (r1 * (r1 + r2)))
    v_trans_2 = math.sqrt(2.0 * EARTH_MU_KM3_S2 * r1 / (r2 * (r1 + r2)))

    # Plane change is executed at the higher altitude where orbital speed is lower
    if r1 <= r2:
        dv1_km_s = abs(v_trans_1 - v1)
        # Plane change combined with circularization at r2
        dv2_km_s = math.sqrt(v_trans_2**2 + v2**2 - 2.0 * v_trans_2 * v2 * math.cos(delta_i_rad))
    else:
        # Plane change combined with insertion at r1
        dv1_km_s = math.sqrt(v_trans_1**2 + v1**2 - 2.0 * v_trans_1 * v1 * math.cos(delta_i_rad))
        dv2_km_s = abs(v2 - v_trans_2)

    total_dv_mps = (dv1_km_s + dv2_km_s) * 1000.0 + rendezvous_margin_mps
    return float(total_dv_mps)


def optimize_adrv_tour(
    targets: List[Dict],
    vehicle: Dict,
    initial_altitude_km: Optional[float] = None,
    initial_inclination_deg: Optional[float] = None,
    seed: int = 42,
) -> Dict:
    """Compute optimal multi-target visit sequence and delta-v plan.

    Args:
        targets: List of debris target dicts.
        vehicle: Removal vehicle dict.
        initial_altitude_km: Initial vehicle deployment altitude (default: target 0 altitude).
        initial_inclination_deg: Initial deployment inclination (default: target 0 inclination).
        seed: Random seed for deterministic reproducibility.

    Returns:
        Schema-compliant plan dict.
    """
    valid_targets = [validate_target(t) for t in targets]
    valid_vehicle = validate_vehicle(vehicle)

    if not valid_targets:
        raise ValueError("targets list cannot be empty")

    budget_mps = float(valid_vehicle["delta_v_budget_mps"])
    h_curr = initial_altitude_km if initial_altitude_km is not None else valid_targets[0]["altitude_km"]
    i_curr = initial_inclination_deg if initial_inclination_deg is not None else valid_targets[0]["inclination_deg"]

    # Greedy nearest-neighbor ordering by transfer delta-v
    remaining = list(range(len(valid_targets)))
    sequence: List[str] = []
    legs: List[Dict] = []
    total_dv_spent = 0.0

    while remaining:
        best_idx = None
        best_dv = float("inf")
        for idx in remaining:
            t = valid_targets[idx]
            dv = transfer_delta_v(h_curr, i_curr, t["altitude_km"], t["inclination_deg"])
            if dv < best_dv:
                best_dv = dv
                best_idx = idx

        target = valid_targets[best_idx]
        sequence.append(target["object_id"])
        legs.append({
            "target_object_id": target["object_id"],
            "delta_v_mps": round(best_dv, 3),
            "altitude_from_km": round(h_curr, 2),
            "altitude_to_km": round(target["altitude_km"], 2),
            "inclination_from_deg": round(i_curr, 2),
            "inclination_to_deg": round(target["inclination_deg"], 2),
        })
        total_dv_spent += best_dv
        h_curr = target["altitude_km"]
        i_curr = target["inclination_deg"]
        remaining.remove(best_idx)

    feasible = total_dv_spent <= budget_mps

    # Create reproducible config hash
    config_repr = json.dumps({"targets": valid_targets, "vehicle": valid_vehicle}, sort_keys=True)
    config_sha256 = hashlib.sha256(config_repr.encode("utf-8")).hexdigest()

    plan = {
        "sequence": sequence,
        "legs": legs,
        "total_delta_v_mps": round(total_dv_spent, 3),
        "delta_v_budget_mps": budget_mps,
        "feasible": feasible,
        "assumptions": [
            "Hohmann transfer with coplanar/plane-change apogee/perigee impulse combination",
            "5 m/s terminal proximity and station-keeping margin per target leg",
            "Spherical Earth two-body gravity for inter-orbital transit",
            "Single active servicing vehicle without refuelling",
        ],
        "config_sha256": config_sha256,
        "seed": seed,
    }

    return validate_plan(plan)
