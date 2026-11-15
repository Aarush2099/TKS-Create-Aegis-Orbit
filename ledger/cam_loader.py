"""CDM Full-State Loader for Collision Avoidance Maneuver (CAM) evaluation.

Extracts relative Cartesian states, orbital semi-major axis, and covariance
elements from the ESA Kelvins archive for specified events.
"""

import csv
import io
import math
from typing import Dict, List, Optional
import zipfile


def load_event_full_states(
    zip_path: str,
    target_events: Dict[str, float],
    member: str = "train_data.csv",
) -> List[Dict]:
    """Load full encounter state for target event_ids matching specific time_to_tca.

    Args:
        zip_path: Path to train_data.zip archive.
        target_events: Mapping of event_id (str) -> expected time_to_tca (float).
        member: Archive member name.

    Returns:
        List of parsed dictionaries in target_events key order with numeric types.
    """
    if not target_events:
        return []

    matched: Dict[str, Dict] = {}

    with zipfile.ZipFile(zip_path) as archive:
        try:
            member_stream = archive.open(member)
        except KeyError as error:
            raise FileNotFoundError(f"Archive member not found: {member}") from error

        with member_stream:
            with io.TextIOWrapper(member_stream, encoding="utf-8-sig", newline="") as text_stream:
                reader = csv.DictReader(text_stream)
                for row in reader:
                    eid = row.get("event_id")
                    if eid in target_events and eid not in matched:
                        try:
                            tca = float(row["time_to_tca"])
                        except (TypeError, ValueError):
                            continue
                        if abs(tca - target_events[eid]) < 1e-5:
                            # Extract numeric fields
                            try:
                                r_vec = [
                                    float(row["relative_position_r"]),
                                    float(row["relative_position_t"]),
                                    float(row["relative_position_n"]),
                                ]
                                v_vec = [
                                    float(row["relative_velocity_r"]),
                                    float(row["relative_velocity_t"]),
                                    float(row["relative_velocity_n"]),
                                ]
                                sma_km = float(row["t_j2k_sma"])
                                sma_m = sma_km * 1000.0

                                # Combined 1-sigma uncertainty
                                t_sig_r = float(row.get("t_sigma_r", 0.0) or 0.0)
                                c_sig_r = float(row.get("c_sigma_r", 0.0) or 0.0)
                                sigma_r = math.sqrt(t_sig_r ** 2 + c_sig_r ** 2)

                                t_sig_t = float(row.get("t_sigma_t", 0.0) or 0.0)
                                c_sig_t = float(row.get("c_sigma_t", 0.0) or 0.0)
                                sigma_t = math.sqrt(t_sig_t ** 2 + c_sig_t ** 2)

                                t_sig_n = float(row.get("t_sigma_n", 0.0) or 0.0)
                                c_sig_n = float(row.get("c_sigma_n", 0.0) or 0.0)
                                sigma_n = math.sqrt(t_sig_n ** 2 + c_sig_n ** 2)

                                risk = None
                                if row.get("risk"):
                                    try:
                                        risk = float(row["risk"])
                                    except (TypeError, ValueError):
                                        pass

                                matched[eid] = {
                                    "event_id": eid,
                                    "satellite_id": str(row.get("mission_id", "")),
                                    "time_to_tca_days": tca,
                                    "miss_distance_m": float(row["miss_distance"]),
                                    "relative_position_m": r_vec,
                                    "relative_velocity_mps": v_vec,
                                    "sma_m": sma_m,
                                    "sigma_r_m": sigma_r,
                                    "sigma_t_m": sigma_t,
                                    "sigma_n_m": sigma_n,
                                    "nominal_risk_log10": risk,
                                    "t_cd_area_over_mass": float(row.get("t_cd_area_over_mass", 0.0) or 0.0),
                                    "c_cd_area_over_mass": float(row.get("c_cd_area_over_mass", 0.0) or 0.0),
                                }
                            except (TypeError, ValueError, KeyError):
                                continue

                            if len(matched) == len(target_events):
                                break

    # Return preserving target_events order
    return [matched[eid] for eid in target_events if eid in matched]


def load_top_ranked_states(
    ranked_csv_path: str,
    zip_path: str,
    top_n: int = 100,
) -> List[Dict]:
    """Read top N events from ranked_events.csv and retrieve their full states."""
    target_events: Dict[str, float] = {}
    with open(ranked_csv_path, "r", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for i, row in enumerate(reader):
            if i >= top_n:
                break
            target_events[row["event_id"]] = float(row["time_to_tca"])

    return load_event_full_states(zip_path, target_events)
