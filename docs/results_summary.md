# Results summary

This note is a verifiable, aggregate summary of the historical simulator
runs that the existing research docs already cite. Every headline number
below was recomputed on 30 November 2026 from the CSVs and manifests in
Ben's local `results/` folder (weights omitted). It is not a new
experiment, and it makes no real-world performance or operational-safety
claim.

**Honest framing, unchanged.** These are simulator-only results on
Clohessy–Wiltshire (CW) dynamics, with an optional full-nonlinear-J2
environment. In the official post-hoc shield comparisons the control
barrier filter was infeasible on every shield-on episode of the original
geometry, so the supervisor ran its unproven heuristic backup. The
shield therefore did not demonstrate safe operation in that setting.
Drag cases that need unsourced ballistic coefficients were not run.

Source archive used for this recount (not committed):
`results_nomodels.zip`, 288,947,989 bytes, SHA-256
`9f0c3915a956665e2ef67e2f9a1d6771baa5a3a2072832ef342abccd40f9d7ab`.
The zip used Windows backslash paths and was re-extracted with those
separators normalised to `/`. Times below are IST (Asia/Calcutta,
UTC+5:30), matching the launch timestamps recorded in the run
manifests.

Small aggregate tables from this recount are in
[`results_public/`](../results_public/). The raw logs (about 810 MB
without model weights) stay untracked. No raw ESA CDM rows are
included.

## Which runs are official

The docs are clear about some directories and silent about others. This
section states the choice rather than deciding it silently.

**Recommended official record**

| Role | Directory | Why |
| --- | --- | --- |
| Unshielded baseline (Step 2C) | `results/rerun_primary_20261014/` | [docs/unshielded_baseline.md](unshielded_baseline.md) names this the verified retraining directory. |
| Exact-CW post-hoc shield comparison (Step 2D) | `results/shield_comparison_20261014/` | Completed exact-CW scope in [docs/shield_comparison.md](shield_comparison.md). |
| CW versus CW+J2 comparison | `results/shield_comparison_cw_vs_j2_20261014/` | Source of [docs/results_cw_vs_j2.md](results_cw_vs_j2.md). |
| Start-state parameter grid (not a closed-loop outcome table) | `results/shield_grid_20261014/` | Cited as the grid reference only. |

The CW aggregates in `shield_comparison_cw_vs_j2_20261014` match the
dedicated exact-CW run to the printed precision (collision counts, mean
infeasible steps, and mean fuel). Either CW table can be quoted; this
note uses the dedicated CW run for exact-CW figures and the combined
run for CW+J2, and records that the CW numbers agree.

**Not official**

- `results/rerun_primary_20261013/` — interrupted start; preserved as
  evidence only. Its last log line is training seed 0 starting; the
  last zip timestamp is 13 Oct 2026, 20:37:52 IST (Asia/Calcutta).
- `results/superseded/20261011_143208/` — earlier perturbation
  sensitivity artifacts, moved aside before Step 2C.

**Earlier unshielded run (corroborating, not the official folder)**

Top-level `results/unshielded_benchmark.csv` and
`results/training_log.csv` (13 Oct 2026, parsed config hash
`ba9c7cbffbc6`) are the earlier run described in
[docs/unshielded_baseline.md](unshielded_baseline.md). Their
`sac_primary` evaluation outcomes are identical to the official 14 Oct
run (same 15/500 collisions, same per-seed counts, same per-episode
fuel and miss distance). The `sac_primary` training logs are
field-for-field identical (2,321 episodes, 836 collided). The parsed
config hashes differ (`ba9c7cbffbc6` vs `75f49d8ad691`). This note
treats 14 Oct as official and the 13 Oct files as a prior corroborating
run, not as a second official result.

**Diagnostic and exploratory (not official performance or safety
settings)**

`shield_feasibility_pilot_20261016`,
`shield_gain_feasibility_pilot_20261016_alpha003`,
`seed4_logging_rerun_20261016`, `task1_sigma_investigation_20261016`,
`training_gap_diagnostic_20261016`, `cbf_root_cause_20261017`,
`original_scenario_feasibility_20261017`, and
`sigma_miss_shield_sweep_20261017`. These inform the open-parameter
discussion and the infeasibility diagnosis. They do not replace the
official baseline or shield tables, and they do not validate
`sigma_miss` or `d_safe`. The exploratory config at
`configs/experiments/sigma_shield_sensitivity/experiment.json` is
already documented as unofficial.

If a different official set is preferred — in particular, treating the
13 Oct top-level files as the headline unshielded CSV, or citing only
the combined CW vs J2 directory for exact-CW as well — that should be
an explicit choice. The numbers above would not change for
`sac_primary` collisions or for the CW shield table.

## Headline numbers

### Unshielded baseline (official: `rerun_primary_20261014`)

Recomputed from
`results/rerun_primary_20261014/unshielded_benchmark.csv` (701 rows;
parsed config hash `75f49d8ad691`). Training seeds 0–4; evaluation
seeds 10000–10099. The 15 `sac_primary` collisions are all from
training seed 1 (15/100); seeds 0, 2, 3, and 4 had 0/100.

| Method | Collisions | Rate | Bootstrap 95% CI | Wilson 95% CI | Mean fuel (m/s) | Mean min. distance (m) |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| `sac_primary` | 15/500 | 0.0300 | 0.016–0.046 | 0.0183–0.0489 | 0.049488 | 10.7593 |
| passive | 53/100 | 0.5300 | 0.44–0.63 | 0.4329–0.6249 | 0 | 10.0699 |
| random | 54/100 | 0.5400 | 0.44–0.65 | 0.4426–0.6344 | 0.033274 | 10.0760 |

The bootstrap interval is a 1,000-resample percentile interval, as in
`benchmarks.run_unshielded_benchmark.bootstrap`. Recomputing it with
NumPy Generator seed 0 reproduces the interval printed at the end of
`results/rerun_primary_20261014/run.log` and the 0.03 (CI 0.016–0.046)
figure in [docs/unshielded_baseline.md](unshielded_baseline.md). The
Wilson interval is reported because later diagnostic write-ups used it
(for example 1.83–4.89% for 15/500). The two intervals are different
estimators, not a disagreement about the 15/500 count.

Band-sampled oracle subset, from the single summary row in the same
CSV (the official file predates the per-episode oracle CSV format):
53/53 passive-colliding encounters were found avoidable by the finite
constant-thrust search; mean best min. distance 10.9206 m. This matches
the 53-encounter subset in the docs. It is a lower-bound feasibility
reference, not a policy result.

Oracle pre-flight (fixed 67.0 m offset, evaluation seeds 10000–10099),
from the first line of `results/rerun_primary_20261014/run.log`:
`passive_collision_count=69 oracle_avoidable_count=69
minimum_margin_m=0.426314`. This matches the docs. The 69-encounter
pre-flight and the 53-encounter band subset are different populations,
as the docs already explain.

Training log, from
`results/rerun_primary_20261014/training_log.csv`: 2,321 `sac_primary`
episodes, 836 collided (36.02%). Per seed: 0: 131/436; 1: 17/346; 2:
30/356; 3: 31/357; 4: 627/826. This matches
[docs/unshielded_baseline.md](unshielded_baseline.md). Training-episode
collision frequency is not a deterministic-policy evaluation metric.

### Post-hoc shield comparison

`d_safe` values are parameter-sweep labels, not derived safe radii.
Shield-off episodes were computed once per policy, evaluation seed, and
truth model, then reused at both parameter values (1,000 shield-off
CSV rows are 500 physical episodes per truth model). Recomputed from
`results/shield_comparison_cw_vs_j2_20261014/shield_comparison.csv`
(4,000 rows). Exact-CW rows match
`results/shield_comparison_20261014/shield_comparison.csv` and
[docs/results_cw_vs_j2.md](results_cw_vs_j2.md).

For `cw_j2` rows the shield drift model is CW-only and the environment
uses full nonlinear J2 acceleration (intentional model mismatch).

| Truth | Parameter label | Infeasible shield-on episodes | Mean infeasible steps | Shield-off collisions | Shield-on collisions | Mean fuel, off (m/s) | Mean fuel, on (m/s) | Mean projected steps, on |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cw | PARAMETER-SWEEP d_safe = 40 m (not a derived safe radius) | 500/500 | 155.6100 | 15/500 (0.0300) | 2/500 (0.0040) | 0.049697 | 0.058950 | 0 |
| cw | PARAMETER-SWEEP d_safe = 67 m (not a derived safe radius) | 500/500 | 264.6100 | 15/500 (0.0300) | 20/500 (0.0400) | 0.049697 | 0.067010 | 0 |
| cw_j2 | PARAMETER-SWEEP d_safe = 40 m (not a derived safe radius) | 500/500 | 155.6260 | 15/500 (0.0300) | 2/500 (0.0040) | 0.049700 | 0.058952 | 0.002 |
| cw_j2 | PARAMETER-SWEEP d_safe = 67 m (not a derived safe radius) | 500/500 | 264.6200 | 15/500 (0.0300) | 20/500 (0.0400) | 0.049700 | 0.067010 | 0 |

Every shield-on collision occurred on an infeasible episode (there were
no never-infeasible shield-on episodes). At 40 m the shield-on
collision count is lower than shield-off; at 67 m it is higher. That is
an outcome of the full supervisor path, including the unproven backup,
not evidence that CBF projection improved safety. Exact-CW runs
recorded zero feasible projections. The CW+J2, 40 m condition recorded
a mean of 0.002 projected steps per episode (one projected step in 500
episodes × 600 steps); [docs/results_cw_vs_j2.md](results_cw_vs_j2.md)
does not mention this, but the later diagnostic recount does.

Episode-level Wilson 95% intervals on these 500-episode cohorts:
shield-off 15/500 is 1.83–4.89%; shield-on at 40 m (2/500) is
0.11–1.45%; shield-on at 67 m (20/500) is 2.60–6.10%; infeasibility
500/500 is 99.24–100%. These match
`results/sigma_miss_shield_sweep_20261017/REPORT.md`.

Start-state grid
(`results/shield_grid_20261014/shield_grid.csv`, 5 rows) matches
[docs/safety_model.md](safety_model.md): for parameter `d_safe` of 30,
40, 50, 60, and 67 m, minimum `h(x0)` is 3589, 2889, 1989, 889, and
0 m², all 202 sampled starts have `h >= 0`, verdict PASS. This is only
an initial radial-vector check, not trajectory behaviour.

### Metric path difference (not a collision-count mismatch)

`sac_primary` collision identity matches between the official
unshielded benchmark and shield-off (same 15 colliding
train-seed/eval-seed pairs). Mean fuel differs slightly: 0.049488 m/s
in the unshielded benchmark versus 0.049697 m/s in shield-off. The
entire difference is on those 15 colliding episodes; the other 485
episodes match. This summary quotes unshielded fuel from the unshielded
CSV and shield-off fuel from the shield CSV, as the existing docs do.

## Run catalogue

Commands are the recorded launches, rewritten with POSIX paths. Use a
fresh empty `--output-dir`. A public clone does not include actor
checkpoints or `results/`, so shield commands need a local `--policy-dir`.
See also the config-hash note below: a rerun with the current
`configs/sac_unshielded.yaml`, or with the archived 15 Oct file, will
not carry the 13–14 Oct parsed hashes.

Policy SHA-256 values are copied from the recorded manifests and
`results/rerun_primary_20261014/policies/index.csv`. The `.pt` weight
files were omitted from the archive used here, so those digests were
not re-hashed in this pass. The five final selected official policies
are:

- seed 0, `sac_primary_seed0_step50000.pt` —
  `f93ee9e47d9bbbce71e32109d67e93533b91f0da3f624bebdf31df102570f2fa`
- seed 1, `sac_primary_seed1_step20000.pt` —
  `045da28b81aba44e434f43cb235becc48278dcfcd97610f709456c9eba48ea97`
- seed 2, `sac_primary_seed2_step30000.pt` —
  `d7121edf816b48e67abd9ca1a3eda854ae4633f9d7d9aeda8e05e997261f6f58`
- seed 3, `sac_primary_seed3_step110000.pt` —
  `00ad81e08bd0884520e23db2b144dbab49c3580c3c6a1f3fdfad7095669a727c`
- seed 4, `sac_primary_seed4_step190000.pt` —
  `e9aca3ed331e3c462c9830b0cf041c43e945b7fbc7704e7d6ae0447321622cf1`

### Official and corroborating runs

**`results/rerun_primary_20261014/`** — official unshielded baseline.
Launch 14 Oct 2026, 01:42:51.439 IST (Asia/Calcutta). Parsed config
hash `75f49d8ad691`. Seeds: train 0–4, eval 10000–10099, methods
`sac_primary` plus passive, random, and the oracle summary row.
Library versions recorded in the manifest: Python 3.14.6, numpy 2.5.4,
pyyaml 6.0.3, torch 2.14.1+cpu. Command:

```
python -m benchmarks.run_unshielded_benchmark --config configs/sac_unshielded.yaml --output-dir <empty-output-dir> --methods sac_primary
```

**Top-level `results/` (13 Oct 2026)** — earlier unshielded run,
corroborating. Parsed config hash `ba9c7cbffbc6`. Same eval seeds;
methods also include proximity-weight ablations
(`sac_ablation_proximity_0.01`: 10/500 collisions;
`sac_ablation_proximity_0.10`: 220/500). Recorded command in
`results/run_manifest.json` (no `--methods` filter):

```
python -m benchmarks.run_unshielded_benchmark --config configs/sac_unshielded.yaml --output-dir <empty-output-dir>
```

**`results/rerun_primary_20261013/`** — interrupted, evidence only.
First log line is the same 67.0 m pre-flight (69 / 69 / 0.426314) at
22.4 s; last progress is `training start method=sac_primary
train_seed=0`. Not used as a result.

**`results/shield_comparison_20261014/`** — official exact-CW shield
comparison. Launch 14 Oct 2026, 15:40:04.911 IST (Asia/Calcutta).
Eval seeds 10000–10099, `d_safe` 40 and 67 m, truth model `cw`,
policies from `results/rerun_primary_20261014/policies`. CW+J2+drag
blocked (`drag ballistic coefficients and atmosphere settings not
sourced; PLACEHOLDER`). Command:

```
python -m benchmarks.run_shield_comparison --config configs/sac_unshielded.yaml --output-dir <empty-output-dir> --policy-dir results/rerun_primary_20261014/policies --d-safe 40 67 --truth-model cw
```

**`results/shield_comparison_cw_vs_j2_20261014/`** — official CW vs
CW+J2 comparison. Launch 14 Oct 2026, 17:07:58.116 IST (Asia/Calcutta);
artifacts continue into 15 Oct. Same seeds, policies, and `d_safe`
values; `--truth-model cw cw_j2`. Drag remains blocked. Command:

```
python -m benchmarks.run_shield_comparison --config configs/sac_unshielded.yaml --output-dir <empty-output-dir> --policy-dir results/rerun_primary_20261014/policies --d-safe 40 67 --truth-model cw cw_j2
```

**`results/shield_grid_20261014/`** — initial-barrier parameter grid,
14 Oct 2026, 14:46 IST (Asia/Calcutta). Not a closed-loop table.

### Diagnostic runs (summary only)

**`shield_feasibility_pilot_20261016`** — 16 Oct 2026, roughly
19:58–20:07 IST (Asia/Calcutta). Policy seed 0, eval seeds 10000–10019,
`d_safe` in {30, 40, 50, 60, 67} m, gains `alpha1 = alpha2 = 0.5 / s`.
All 20/20 shield-on episodes at every radius were infeasible, with zero
projections. Mean backup steps 114.35, 157.25, 198.55, 239.65, 264.80;
zero collisions. Shared shield-off baseline: 0/20 collisions, mean fuel
0.064017 m/s, minimum miss 10.654201 m. Recomputed values match
`REPORT.md`.

**`shield_gain_feasibility_pilot_20261016_alpha003`** — same policy and
seeds, gains 0.003 / s. All 100 shield-on episodes were feasible only
because every step was a pass-through (zero projections, fuel and
collisions identical to the unshielded baseline). Not an active shield
regime.

**`sigma_miss_shield_sweep_20261017`** — 17 Oct 2026, about
20:09–20:30 IST (Asia/Calcutta). Recounted the official shield tables,
ran a 20-episode unshielded baseline reproduction (0/20 collisions on
seeds 10000–10019, policy seed 0), and algebraically screened trial
`sigma_miss` values. See [Open parameters](#open-parameters-summary).
Reproduction command recorded in its report:

```
python scripts/run_sigma_miss_baseline.py --output-dir <empty-output-dir>
```

**`task1_sigma_investigation_20261016`** — dataset-recovery write-up,
not a closed-loop run. No `sigma_miss` was calculated. See
[docs/task1_sigma_request.md](task1_sigma_request.md) and the open
parameters section in [docs/claims_and_scope.md](claims_and_scope.md).

**`cbf_root_cause_20261017`** and
**`original_scenario_feasibility_20261017`** — diagnostics of why the
original-geometry shield is infeasible. They conclude that the
implemented continuous-time HOCBF halfspace often has an empty
intersection with the configured actuator box, and that an
intervention-labelling bug (now fixed in the tree) does not remove
that infeasibility. They do not produce a sourced `sigma_miss` or a
validated `d_safe`.

**`training_gap_diagnostic_20261016`** and
**`seed4_logging_rerun_20261016`** — analyses of the
training-versus-evaluation collision gap, especially seed 4. They do
not change the official 15/500 evaluation result.

**`results/superseded/20261011_143208/`** — pre-Step 2C perturbation
sensitivity; not used.

## Open-parameters summary

The official configuration still leaves `sigma_miss_m` null, treats
`d_safe` sweep values as exploratory only, and excludes drag cases that
need unsourced ballistic coefficients. None of the investigation values
below is a validated physical parameter. The canonical write-up is the
Open parameters section of
[docs/claims_and_scope.md](claims_and_scope.md), which also links
[docs/task1_sigma_request.md](task1_sigma_request.md).

`task1_sigma_investigation_20261016` validated a local copy of the ESA
Kelvins training archive (size and SHA-256 matched the expected
digest) but did not compute or accept a `sigma_miss`. Event-row
selection, epoch/frame compatibility, and the joint-covariance
assumption remain blocked.

`sigma_miss_shield_sweep_20261017` screened trial `sigma_miss` values
of 100, 250, 500, 1,000, 1,500, and 2,000 m through
`d_safe = R_hbr + k_sigma * sigma_miss` with the placeholder
`k_sigma = 3` and `R_hbr = 10 m`. Every candidate puts the 67 m
minimum training start outside the barrier (`h < 0`). No closed-loop
sigma sweep was run. An algebraic compatibility remark in that report,
`sigma_miss <= 19 m` if those placeholders are held fixed, is only a
geometric bound on the configured start set. It is not an uncertainty
estimate and is not accepted here.

## Cross-checks and mismatches

These are disagreements or gaps relative to the existing docs or to
the current repository files. Collision counts in the official tables
recomputed cleanly.

1. **The 15 Oct frozen file was found; the 13–14 Oct parsed hashes
   were not.** On 30 Nov 2026 the working-tree file
   `C:\Users\Aarush\TKS Create Aegis Orbit\configs\sac_unshielded.yaml`
   was copied read-only from Ben's computer. Its last write time was
   14 Oct 2026, 4:24:55 PM IST (Asia/Calcutta). Its SHA-256 is
   `098391214ac211765190e2c84b81f60a51ee5c8d9d5ce4cf3aa5eae5c2ec6426`,
   which is the exact digest later diagnostics froze as of 15 Oct 2026
   in [docs/results_cw_vs_j2.md](results_cw_vs_j2.md). Those exact
   bytes are archived at
   [`configs/archive/sac_unshielded_20261014.yaml`](../configs/archive/sac_unshielded_20261014.yaml)
   and are not used to overwrite the current official config path.
   The archived file uses CRLF line endings. The current
   `configs/sac_unshielded.yaml` is the same text with LF endings and
   therefore hashes to
   `6493e571de580870d551eec8e3ff31bce32cc32a1ffe0084d7f2990168177fcd`.
   Both files parse to the same config and the same parsed hash
   `f67d7f9490fd`. That is not the hash recorded by the official
   unshielded run (`75f49d8ad691` at 14 Oct 2026, 01:42 IST
   (Asia/Calcutta)) or by the earlier 13 Oct run (`ba9c7cbffbc6`).
   No copy that parses to either of those hashes was present under
   the project tree, and the project's local Git history (first
   commit 18 Oct 2026) already has the LF form of this same content.
   A rerun with the current or archived file will not carry the
   13–14 Oct parsed hashes. This summary does not change the current
   config.

2. **The reward formula in [docs/unshielded_baseline.md](unshielded_baseline.md)
   has been corrected.** It previously wrote
   `-1000 ||u|| - 100 max(0, d_safe - distance) - 100 I(collision) + 1
   I(horizon survived)`. It now follows
   `benchmarks/run_unshielded_benchmark.py` (`reward_components`) and
   the official config: `fuel_weight = 1.0`, `collision_penalty = 100`,
   `proximity_weight = 0` on the primary run, and `survival_bonus = 10`.
   The evaluation collision tables did not depend on that scaling.

3. **The 67.5 m endpoint confirmation is not in the available
   artifacts.** The unshielded baseline doc says the band was
   confirmed on 100 encounters at each endpoint, including a 36%
   passive collision rate and 0.589 m worst oracle margin at 67.5 m,
   and that "the benchmark must report the 67.5 m endpoint separately
   from the uniform-band result." No 67.5 m endpoint table appears in
   the official CSVs used here. The 67.0 m pre-flight figures (69%,
   0.426314 m) are in the official run log and were recomputed as
   recorded there. The 67.5 m figures could not be recomputed from
   this dump.

4. **Policy-verification counts were not re-run.** The unshielded
   baseline doc reports 19 indexed files hashed, 0 hash mismatches, 5
   final policies re-evaluated, 500 episodes, and maximum difference
   0. The archive used here contains the 19 policy sidecar JSON files
   and `index.csv`, but not the `.pt` weights, so that verification
   was not repeated.

5. **CI estimator label.** As noted above, 0.016–0.046 is the
   bootstrap interval; the Wilson interval for the same 15/500 is
   0.0183–0.0489. The count is not in dispute.

## What is committed in `results_public/`

These files are small aggregates only (about 15 KB together). They are
not a substitute for the full local `results/` tree and contain no raw
CDM rows and no 800 MB logs.

| File | Size | Contents |
| --- | ---: | --- |
| `unshielded_official_summary.json` | 7 KB | Official unshielded methods, per-seed rates, training-log counts, command and caveats |
| `unshielded_official_by_method.csv` | 1 KB | Passive, random, and `sac_primary` aggregates |
| `unshielded_official_per_seed.csv` | 1 KB | `sac_primary` rates by training seed |
| `shield_official_by_condition.csv` | 2 KB | Official shield table, all eight truth/parameter/condition groups |
| `shield_grid.csv` | 1 KB | Five-row start-state grid |
| `sigma_screen.csv` | 2 KB | Algebraic `sigma_miss` screen, labelled as unvalidated |
| `run_inventory.json` | 1 KB | Official vs diagnostic directory inventory |

The historical `results/` directory remains gitignored.
