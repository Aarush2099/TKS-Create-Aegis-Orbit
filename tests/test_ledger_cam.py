"""Tests for Collision Avoidance Maneuver (CAM) analytics and loader."""

import io
import math
import zipfile
import numpy as np
import pytest

from aegis_orbit.envs.cw_relative_dynamics import cw_state_transition
from ledger.cam import (
    keplerian_mean_motion,
    solve_tangential_cam,
    solve_optimal_cam,
    low_thrust_burn_duration,
    estimate_collision_risk_2d,
    evaluate_event_cam,
)
from ledger.cam_loader import load_event_full_states
from ledger.evaluate_cam import export_cam_csv


def test_keplerian_mean_motion():
    sma = 7000e3  # 7000 km
    n = keplerian_mean_motion(sma)
    # T = 2 * pi * sqrt(a^3 / mu) ~ 5828 s, n ~ 1.078e-3 rad/s
    assert 0.0010 < n < 0.0011

    with pytest.raises(ValueError):
        keplerian_mean_motion(0.0)
    with pytest.raises(ValueError):
        keplerian_mean_motion(-1000.0)


def test_solve_tangential_cam_already_safe():
    r_nom = np.array([1200.0, 0.0, 0.0])
    phi_rv = np.eye(3)
    dv = solve_tangential_cam(r_nom, phi_rv, d_safe=1000.0)
    assert dv == 0.0


def test_solve_tangential_cam_reaches_exact_boundary():
    n = 0.001
    tau = 86400.0  # 1 day
    phi = cw_state_transition(n, tau)
    phi_rv = phi[:3, 3:]

    r_nom = np.array([20.0, -10.0, 5.0])
    d_safe = 1000.0

    dv_t = solve_tangential_cam(r_nom, phi_rv, d_safe)
    r_post = r_nom + phi_rv[:, 1] * dv_t

    assert math.isclose(float(np.linalg.norm(r_post)), d_safe, rel_tol=1e-9)


def test_solve_optimal_cam_bounded_and_more_efficient_than_tangential():
    n = 0.001
    tau = 86400.0
    phi = cw_state_transition(n, tau)
    phi_rv = phi[:3, 3:]

    r_nom = np.array([30.0, -15.0, 10.0])
    d_safe = 1500.0

    dv_t = solve_tangential_cam(r_nom, phi_rv, d_safe)
    dv_opt, r_post_opt = solve_optimal_cam(r_nom, phi_rv, d_safe)

    assert math.isclose(float(np.linalg.norm(r_post_opt)), d_safe, rel_tol=1e-9)
    # Optimal norm must be less than or equal to pure tangential magnitude
    assert np.linalg.norm(dv_opt) <= abs(dv_t) + 1e-12


def test_low_thrust_burn_duration():
    dv = 0.01  # 1 cm/s
    u_max = 1e-4  # 0.1 mm/s^2
    assert low_thrust_burn_duration(dv, u_max) == 100.0
    assert low_thrust_burn_duration(-dv, u_max) == 100.0

    with pytest.raises(ValueError):
        low_thrust_burn_duration(dv, u_max_mps2=-1e-4)


def test_estimate_collision_risk_drops_with_distance():
    r_close = np.array([5.0, 5.0, 0.0])
    r_far = np.array([500.0, 500.0, 0.0])
    sigma_r, sigma_t = 10.0, 50.0

    risk_close = estimate_collision_risk_2d(r_close, sigma_r, sigma_t)
    risk_far = estimate_collision_risk_2d(r_far, sigma_r, sigma_t)

    assert risk_close > risk_far


def test_evaluate_event_cam_structure():
    r_nom = np.array([10.0, 20.0, -5.0])
    sol = evaluate_event_cam(
        event_id="123",
        satellite_id="1",
        time_to_tca_days=1.5,
        r_nom=r_nom,
        sma_m=7000e3,
        d_safe=1000.0,
        u_max_mps2=1e-4,
        nominal_risk_log10=-3.5,
        sigma_r=15.0,
        sigma_t=60.0,
    )
    assert sol.event_id == "123"
    assert math.isclose(sol.post_miss_distance_optimal_m, 1000.0, rel_tol=1e-8)
    assert sol.low_thrust_burn_s > 0.0
    assert sol.low_thrust_duty_cycle < 1.0


def test_load_event_full_states_mock(tmp_path):
    zip_path = tmp_path / "mock_cdm.zip"
    header = (
        "event_id,mission_id,time_to_tca,miss_distance,"
        "relative_position_r,relative_position_t,relative_position_n,"
        "relative_velocity_r,relative_velocity_t,relative_velocity_n,"
        "t_j2k_sma,t_sigma_r,c_sigma_r,t_sigma_t,c_sigma_t,t_sigma_n,c_sigma_n,risk\n"
    )
    row = (
        "999,12,1.5,45.0,"
        "10.0,20.0,-30.0,"
        "0.1,-14000.0,500.0,"
        "7050.0,3.0,4.0,20.0,20.0,1.0,1.0,-2.5\n"
    )
    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr("train_data.csv", header + row)

    states = load_event_full_states(str(zip_path), {"999": 1.5})
    assert len(states) == 1
    s = states[0]
    assert s["event_id"] == "999"
    assert s["satellite_id"] == "12"
    assert s["relative_position_m"] == [10.0, 20.0, -30.0]
    assert s["sma_m"] == 7050000.0
    # sqrt(3^2 + 4^2) = 5.0
    assert math.isclose(s["sigma_r_m"], 5.0)


def test_export_cam_csv_overwrite_guard(tmp_path):
    out_csv = tmp_path / "test_out.csv"
    data = [{"rank": 1, "event_id": "1", "satellite_id": "2", "nominal_miss_m": "50.0"}]
    # First write succeeds
    export_cam_csv([], str(out_csv))
    assert out_csv.exists()

    # Second write without force fails
    with pytest.raises(FileExistsError):
        export_cam_csv([], str(out_csv), force=False)

    # Second write with force succeeds
    export_cam_csv([], str(out_csv), force=True)
