"""CLI tool to evaluate Collision Avoidance Maneuver (CAM) feasibility across top-ranked events.

Computes required delta_v, low-thrust burn durations, and risk mitigations for
the highest-risk conjunction events identified in the screening ledger.
"""

import argparse
import csv
from pathlib import Path
import numpy as np

from ledger.cam import evaluate_event_cam
from ledger.cam_loader import load_top_ranked_states


_CAM_FIELDNAMES = (
    "rank",
    "event_id",
    "satellite_id",
    "nominal_miss_m",
    "time_to_tca_days",
    "time_to_tca_hours",
    "sma_km",
    "dv_tangential_1km_mm_s",
    "dv_optimal_1km_mm_s",
    "burn_time_1km_s",
    "dv_tangential_5km_mm_s",
    "dv_optimal_5km_mm_s",
    "burn_time_5km_s",
    "nominal_risk_log10",
    "post_risk_1km_log10",
    "post_risk_5km_log10",
)


def evaluate_top_events(
    ranked_csv_path: str = "ledger_output/ranked_events.csv",
    archive_path: str = "data/external/esa_cdm/train_data.zip",
    top_n: int = 100,
    u_max_mps2: float = 1e-4,
):
    """Evaluate CAM metrics for top N ranked conjunctions."""
    states = load_top_ranked_states(ranked_csv_path, archive_path, top_n=top_n)
    results = []

    for rank, state in enumerate(states, start=1):
        r_nom = np.array(state["relative_position_m"])
        sol_1k = evaluate_event_cam(
            event_id=state["event_id"],
            satellite_id=state["satellite_id"],
            time_to_tca_days=state["time_to_tca_days"],
            r_nom=r_nom,
            sma_m=state["sma_m"],
            d_safe=1000.0,
            u_max_mps2=u_max_mps2,
            nominal_risk_log10=state["nominal_risk_log10"],
            sigma_r=state["sigma_r_m"],
            sigma_t=state["sigma_t_m"],
        )
        sol_5k = evaluate_event_cam(
            event_id=state["event_id"],
            satellite_id=state["satellite_id"],
            time_to_tca_days=state["time_to_tca_days"],
            r_nom=r_nom,
            sma_m=state["sma_m"],
            d_safe=5000.0,
            u_max_mps2=u_max_mps2,
            nominal_risk_log10=state["nominal_risk_log10"],
            sigma_r=state["sigma_r_m"],
            sigma_t=state["sigma_t_m"],
        )

        row = {
            "rank": rank,
            "event_id": state["event_id"],
            "satellite_id": state["satellite_id"],
            "nominal_miss_m": f"{state['miss_distance_m']:.1f}",
            "time_to_tca_days": f"{state['time_to_tca_days']:.3f}",
            "time_to_tca_hours": f"{(state['time_to_tca_days'] * 24.0):.1f}",
            "sma_km": f"{(state['sma_m'] / 1000.0):.1f}",
            "dv_tangential_1km_mm_s": f"{(sol_1k.delta_v_tangential_mps * 1000.0):.3f}",
            "dv_optimal_1km_mm_s": f"{(sol_1k.delta_v_optimal_norm_mps * 1000.0):.3f}",
            "burn_time_1km_s": f"{sol_1k.low_thrust_burn_s:.1f}",
            "dv_tangential_5km_mm_s": f"{(sol_5k.delta_v_tangential_mps * 1000.0):.3f}",
            "dv_optimal_5km_mm_s": f"{(sol_5k.delta_v_optimal_norm_mps * 1000.0):.3f}",
            "burn_time_5km_s": f"{sol_5k.low_thrust_burn_s:.1f}",
            "nominal_risk_log10": f"{state['nominal_risk_log10']:.2f}" if state["nominal_risk_log10"] is not None else "N/A",
            "post_risk_1km_log10": f"{sol_1k.post_collision_risk_log10:.2f}" if sol_1k.post_collision_risk_log10 is not None else "N/A",
            "post_risk_5km_log10": f"{sol_5k.post_collision_risk_log10:.2f}" if sol_5k.post_collision_risk_log10 is not None else "N/A",
        }
        results.append(row)

    return results


def export_cam_csv(results, output_path: str, force: bool = False):
    """Write CAM evaluation results to CSV."""
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    mode = "w" if force else "x"
    with out_file.open(mode, newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=_CAM_FIELDNAMES)
        writer.writeheader()
        writer.writerows(results)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluate CAM feasibility on top ledger events.")
    parser.add_argument("--ranked-csv", default="ledger_output/ranked_events.csv", help="Input ranked events CSV")
    parser.add_argument("--archive", default="data/external/esa_cdm/train_data.zip", help="ESA CDM zip archive")
    parser.add_argument("--top-n", type=int, default=100, help="Number of top events to evaluate (default: 100)")
    parser.add_argument("--out", default="ledger_output/cam_evaluation.csv", help="Output CSV path")
    parser.add_argument("--force", action="store_true", help="Overwrite existing output CSV")
    args = parser.parse_args(argv)

    print(f"Loading top {args.top_n} events from {args.ranked_csv}...")
    results = evaluate_top_events(args.ranked_csv, args.archive, top_n=args.top_n)

    export_cam_csv(results, args.out, force=args.force)
    print(f"Exported {len(results)} evaluated CAM entries to {args.out}")

    # Display summary statistics
    dv_1k = [float(r["dv_optimal_1km_mm_s"]) for r in results]
    dv_5k = [float(r["dv_optimal_5km_mm_s"]) for r in results]
    burn_1k = [float(r["burn_time_1km_s"]) for r in results]
    burn_5k = [float(r["burn_time_5km_s"]) for r in results]

    print("\n=== Summary Statistics (Top 100 Events) ===")
    print(f"1 km Clearance Delta-V (Optimal):")
    print(f"  Mean: {np.mean(dv_1k):.3f} mm/s | Median: {np.median(dv_1k):.3f} mm/s | Max: {np.max(dv_1k):.3f} mm/s")
    print(f"  Mean Low-Thrust Burn Time (u_max=1e-4 m/s^2): {np.mean(burn_1k):.1f} s (~{np.mean(burn_1k)/60.0:.2f} min)")
    print(f"5 km Clearance Delta-V (Optimal):")
    print(f"  Mean: {np.mean(dv_5k):.3f} mm/s | Median: {np.median(dv_5k):.3f} mm/s | Max: {np.max(dv_5k):.3f} mm/s")
    print(f"  Mean Low-Thrust Burn Time: {np.mean(burn_5k):.1f} s (~{np.mean(burn_5k)/60.0:.2f} min)")


if __name__ == "__main__":
    main()
