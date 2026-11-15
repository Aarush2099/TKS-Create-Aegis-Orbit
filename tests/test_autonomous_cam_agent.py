"""Tests for AutonomousCAMAgent decision pipeline."""

import math
import numpy as np
import pytest

from aegis_orbit.agents import AutonomousCAMAgent, ConjunctionDecision


def test_autonomous_cam_agent_monitor_safe_event():
    agent = AutonomousCAMAgent(
        risk_threshold_log10=-4.0,
        distance_threshold_m=1000.0,
        target_clearance_m=2000.0,
    )

    safe_event = {
        "event_id": "EV-SAFE",
        "satellite_id": "SAT-1",
        "time_to_tca_days": 2.0,
        "relative_position_m": [3000.0, 5000.0, 1000.0],
        "sma_m": 7000e3,
        "nominal_risk_log10": -8.0,
    }

    decision = agent.evaluate_conjunction(safe_event)
    assert decision.decision == "MONITOR"
    assert decision.delta_v_norm_mps == 0.0
    assert decision.fuel_cost_m_s == 0.0
    assert decision.burn_duration_s == 0.0
    assert decision.post_miss_distance_m == decision.nominal_miss_distance_m


def test_autonomous_cam_agent_maneuver_critical_event():
    agent = AutonomousCAMAgent(
        risk_threshold_log10=-4.0,
        distance_threshold_m=1000.0,
        target_clearance_m=2000.0,
        u_max_mps2=1e-4,
    )

    critical_event = {
        "event_id": "EV-CRIT",
        "satellite_id": "SAT-2",
        "time_to_tca_days": 1.5,
        "relative_position_m": [30.0, -15.0, 10.0],  # ~35m nominal miss
        "sma_m": 7080e3,
        "nominal_risk_log10": -2.8,  # > -4.0 trigger
        "sigma_r_m": 15.0,
        "sigma_t_m": 80.0,
    }

    decision = agent.evaluate_conjunction(critical_event)
    assert decision.decision == "MANEUVER"
    assert decision.delta_v_norm_mps > 0.0
    # Clearance reached
    assert math.isclose(decision.post_miss_distance_m, 2000.0, rel_tol=1e-6)
    # Burn duration calculated
    assert math.isclose(decision.burn_duration_s, decision.delta_v_norm_mps / 1e-4)
    # Risk mitigated significantly
    assert decision.post_risk_log10 < decision.nominal_risk_log10
    # ROE passive clearance is positive
    assert decision.passive_roe_clearance_m > 0.0


def test_autonomous_cam_agent_batch_processing():
    agent = AutonomousCAMAgent()
    events = [
        {
            "event_id": "1",
            "satellite_id": "A",
            "time_to_tca_days": 1.0,
            "relative_position_m": [50.0, 0.0, 0.0],
            "sma_m": 7000e3,
            "nominal_risk_log10": -3.0,
        },
        {
            "event_id": "2",
            "satellite_id": "B",
            "time_to_tca_days": 2.5,
            "relative_position_m": [10000.0, 0.0, 0.0],
            "sma_m": 7000e3,
            "nominal_risk_log10": -9.0,
        },
    ]

    decisions = agent.process_conjunction_batch(events)
    assert len(decisions) == 2
    assert decisions[0].decision == "MANEUVER"
    assert decisions[1].decision == "MONITOR"
