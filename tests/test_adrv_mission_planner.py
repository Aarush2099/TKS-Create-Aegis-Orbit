"""Tests for Active Debris Removal Vehicle (ADRV) mission planner."""

import math
import pytest

from planning import optimize_adrv_tour, transfer_delta_v, validate_plan


def test_transfer_delta_v_identical_orbit():
    # Identical altitude and inclination
    dv = transfer_delta_v(h1_km=700.0, i1_deg=98.0, h2_km=700.0, i2_deg=98.0, rendezvous_margin_mps=5.0)
    assert math.isclose(dv, 5.0, rel_tol=1e-6)


def test_transfer_delta_v_altitude_and_inclination():
    # Hohmann altitude raise from 600km to 800km with 0.1 deg plane change
    dv = transfer_delta_v(h1_km=600.0, i1_deg=98.0, h2_km=800.0, i2_deg=98.1)
    # Altitude change is ~108 m/s, plane change ~13 m/s, margin 5 m/s -> ~125 m/s
    assert 110.0 < dv < 140.0


def test_optimize_adrv_tour_schema_and_feasibility():
    targets = [
        {
            "object_id": "DEB-1",
            "object_id_source": "test",
            "mass_kg": 150.0,
            "mass_kg_source": "test",
            "altitude_km": 720.0,
            "altitude_km_source": "test",
            "inclination_deg": 98.2,
            "inclination_deg_source": "test",
            "tumble_rate_deg_s": 1.5,
            "tumble_rate_deg_s_source": "test",
        },
        {
            "object_id": "DEB-2",
            "object_id_source": "test",
            "mass_kg": 300.0,
            "mass_kg_source": "test",
            "altitude_km": 740.0,
            "altitude_km_source": "test",
            "inclination_deg": 98.25,
            "inclination_deg_source": "test",
            "tumble_rate_deg_s": None,
            "tumble_rate_deg_s_source": "unknown",
        },
        {
            "object_id": "DEB-3",
            "object_id_source": "test",
            "mass_kg": 50.0,
            "mass_kg_source": "test",
            "altitude_km": 710.0,
            "altitude_km_source": "test",
            "inclination_deg": 98.15,
            "inclination_deg_source": "test",
            "tumble_rate_deg_s": None,
            "tumble_rate_deg_s_source": "unknown",
        },
    ]

    vehicle = {
        "vehicle_id": "CHASER-1",
        "vehicle_id_source": "test",
        "dry_mass_kg": 500.0,
        "dry_mass_kg_source": "test",
        "delta_v_budget_mps": 200.0,
        "delta_v_budget_mps_source": "test",
        "u_max_mps2": 0.05,
        "u_max_mps2_source": "test",
    }

    plan = optimize_adrv_tour(targets, vehicle, seed=123)

    # Validates schema
    assert validate_plan(plan) == plan
    assert len(plan["sequence"]) == 3
    assert len(plan["legs"]) == 3
    assert plan["feasible"] is True
    assert plan["total_delta_v_mps"] < 200.0


def test_optimize_adrv_tour_infeasible_budget():
    targets = [
        {
            "object_id": "DEB-A",
            "object_id_source": "test",
            "mass_kg": 100.0,
            "mass_kg_source": "test",
            "altitude_km": 400.0,
            "altitude_km_source": "test",
            "inclination_deg": 50.0,
            "inclination_deg_source": "test",
            "tumble_rate_deg_s": None,
            "tumble_rate_deg_s_source": "unknown",
        },
        {
            "object_id": "DEB-B",
            "object_id_source": "test",
            "mass_kg": 100.0,
            "mass_kg_source": "test",
            "altitude_km": 1200.0,
            "altitude_km_source": "test",
            "inclination_deg": 65.0,  # 15 degree plane change (~1900 m/s!)
            "inclination_deg_source": "test",
            "tumble_rate_deg_s": None,
            "tumble_rate_deg_s_source": "unknown",
        },
    ]

    vehicle = {
        "vehicle_id": "CHASER-SMALL",
        "vehicle_id_source": "test",
        "dry_mass_kg": 200.0,
        "dry_mass_kg_source": "test",
        "delta_v_budget_mps": 100.0,  # Far too low
        "delta_v_budget_mps_source": "test",
        "u_max_mps2": 0.01,
        "u_max_mps2_source": "test",
    }

    plan = optimize_adrv_tour(targets, vehicle, seed=999)
    assert plan["feasible"] is False
