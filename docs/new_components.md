# New Components: Assumptions and Scope Limits

This document records the scope, model assumptions, claim limits, and open items
for recent additions to the repository.

## 1. Scope

The components covered by this record are:

| Component | Path | Description |
|---|---|---|
| CAM solver | `ledger/cam.py` | Linearized impulsive and low-thrust collision avoidance maneuver calculations |
| CDM state loader | `ledger/cam_loader.py` | In-memory extraction of relative states and archive covariance fields |
| CAM evaluation CLI | `ledger/evaluate_cam.py` | Batch evaluation across screening ledger outputs |
| ROE barrier option | `aegis_orbit/shields/roe_barrier.py` | Opt-in Relative Orbital Elements barrier formulation (`barrier_type="roe"`) |
| ADRV planner | `planning/mission_planner.py` | Multi-target tour sequencing and Delta-v budgeting under `docs/remodel_schema.md` |
| Autonomous triage agent | `aegis_orbit/agents/autonomous_cam_agent.py` | Rule-based triage and maneuver calculation pipeline |

## 2. Model Assumptions

The calculations and models implemented in these components operate under the following explicit assumptions:

* **Linearized dynamics:** Relative motion models use linearized Clohessy-Wiltshire (CW) equations or Gauss variational equations about a circular reference orbit.
* **Perturbations excluded:** Neither Earth oblateness ($J_2$) nor atmospheric drag is included in the CAM solver or ADRV tour planner calculations.
* **Actuation model:** Maneuvers are modeled as ideal impulsive velocity increments or constant low-thrust burns without thruster slew, attitude dynamics, or finite burn losses.
* **Unsourced parameters:** The physical hard-body radius (10.0 m) and archive covariance fields are unvalidated placeholders and are not formally sourced in this repository.

## 3. Status of Claims

Computed Delta-v, burn duration, and separation values are numerical outputs of the linearized models under the assumptions stated above. They are simulation outputs, not flight evidence or propagated truth results.

Probability-of-collision estimates are descriptive model values and are not reproducible as verified physical risks because the underlying covariance inputs are not documented or calibrated.

## 4. Default Behavior

The default configuration of `ControlBarrierShield` is unchanged:

* `barrier_type` defaults to `"spatial"`.
* The `"roe"` barrier formulation is strictly opt-in via `barrier_type="roe"`.
* The default `"spatial"` path was verified for exact numerical output equivalence against the prior commit (`4088cb1`) across 200 synthetic states (SHA-256: `ed576292cab4cef8d468a38d15717b6e3cc3e462390823e7369198516d62d7b4`).

## 5. Not Claimed

This repository does not claim:

* That the autonomous triage agent avoids debris in operational orbit.
* That the Soft Actor-Critic (SAC) reinforcement learning policy has been retrained on these new models.
* Any general ROE clearance margin or safety bound under perturbed orbital dynamics.

## 6. Open Items

The following technical items remain open:

1. Formally source and validate a physical relative covariance model for `sigma_miss`.
2. Propagate a post-maneuver trajectory using the full nonlinear two-body plus $J_2$ plus drag integration model.
3. Rerun a historical shield comparison benchmark against its original archived CSV artifacts to verify long-horizon consistency.
