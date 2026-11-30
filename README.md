# AegisOrbit

Research prototype for satellite conjunction simulation: Soft Actor-Critic, Clohessy-Wiltshire dynamics, optional J2/drag, and a control-barrier-function action filter, plus an ESA CDM screening ledger.

AegisOrbit is a research prototype for satellite conjunction simulations using
Soft Actor-Critic (SAC), Clohessy-Wiltshire relative dynamics, optional J2/drag
perturbations, and a control-barrier-function (CBF) action filter.

## Repository layout

| Path | Description |
|---|---|
| `ledger/` | Screening ledger for ESA CDM conjunction events (see [ledger/README.md](ledger/README.md)) |
| `aegis_orbit/`, `planning/`, `benchmarks/`, `configs/`, `scripts/` | Simulator and shield feasibility work (see [docs/shield_comparison.md](docs/shield_comparison.md) and [docs/unshielded_baseline.md](docs/unshielded_baseline.md)) |
| `results/` | Local historical research outputs referenced by docs and benchmarks; not tracked |
| `docs/` | Research record and rules; start with [docs/results_summary.md](docs/results_summary.md) and [docs/claims_and_scope.md](docs/claims_and_scope.md); `docs/cleanup/` holds internal audit files |
| `results_public/` | Small aggregate CSVs and JSON recomputed from the local historical `results/` tree; no raw logs or CDM rows |
| `tests/` | Pytest suite |
| `data/` | Local external data, not tracked (see [ledger/README.md](ledger/README.md)) |

## Research Status

This code is for controlled numerical experiments, not operational flight use.
The CBF filter can project actions only when its barrier halfspace intersects
the configured actuator box. Infeasible steps use a heuristic backup that has
no safety proof. In the simulator results, shield decisions were infeasible
for the original geometry; the shield therefore did not demonstrate safe
operation in that setting. Baseline and shield results are simulator results,
not evidence of real-world performance. Detailed root-cause reports are local
analysis artifacts under `results/` and are not included in a public source
clone. A verifiable aggregate recount of the official runs is in
[docs/results_summary.md](docs/results_summary.md).

### Open parameters

These inputs are unresolved. None of them is a validated physical parameter.
The full write-up is the Open parameters section of
[docs/claims_and_scope.md](docs/claims_and_scope.md).

- **`sigma_miss_m`** is `null` (unsourced) in the official configuration.
  Sourcing it requires the definition, provenance, `k_sigma` justification,
  and start-state acceptance test in
  [docs/task1_sigma_request.md](docs/task1_sigma_request.md). A later
  archive investigation did not compute or accept a value. An algebraic
  screen of trial values (100–2,000 m with a placeholder multiplier)
  placed every configured training start outside the barrier; that screen
  does not validate any uncertainty figure.
- **`d_safe`** values used in comparisons (30, 40, 50, 60, and 67 m) are
  exploratory parameter-sweep labels only, not derived or accepted safety
  thresholds. In the official original-geometry comparisons the shield was
  infeasible on every shield-on episode.
- **Drag ballistic coefficients** for chief and deputy are unsourced
  placeholders, so CW+J2+drag comparisons are excluded.

The configuration under
`configs/experiments/sigma_shield_sensitivity/experiment.json` is an
exploratory simulator sensitivity specification, not an official configuration
or a validated safety setting.

## Installation

Python 3.10 or newer is required.

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

POSIX:

```sh
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt && pip install -e .
```

## Tests

Run the fast suite:

```powershell
python -m pytest -m "not slow" -q
```

Run tests marked slow separately:

```powershell
python -m pytest -m slow -q
```

`tests/test_launch_script.ps1` is a separate Windows PowerShell test; pytest
does not run it. It checks that the retraining launcher refuses a non-empty
output directory. Run it from the repository root after creating the
installation above:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\test_launch_script.ps1
```

## Example Commands

The perturbation sensitivity command requires an output directory and refuses
to overwrite existing artifacts:

```powershell
python -m benchmarks.perturbation_sensitivity --output-dir "$env:TEMP\aegis-orbit-perturbation"
```

The main benchmark can train/evaluate policies and write results to the
specified output directory. Use a separate temporary configuration/output
directory for diagnostic runs; do not point exploratory runs at historical
result folders.

```powershell
python -m benchmarks.run_unshielded_benchmark --config <temporary-config.yaml> --output-dir <temporary-output-folder>
```

The PowerShell launchers also require an explicit `-OutputDir`. Choose a
dedicated path such as `results\my-run`; these generated outputs are ignored
by Git and are not part of the public release. The shield-comparison launcher
uses `results\rerun_primary_20261014\policies` as its default policy input,
which is not included in a public clone, so provide an available `-PolicyDir`
when using it.

## Reproducibility and external data

Actor checkpoints (`*.pt`), historical result tables and logs under
`results/`, and the ESA/Kelvins archive under `data/external/esa_cdm/` are
not in this repository or its Git history. `.gitignore` excludes them, and
there are no Git LFS objects to fetch, so cloning the source does not
require Git LFS. `.gitattributes` names those paths as LFS patterns only; it
does not add the files.

Place a separately obtained archive at
`data/external/esa_cdm/train_data.zip` before ledger commands that read it.
The archive remains subject to its upstream terms and is not covered by this
repository's MIT license. See [ledger/README.md](ledger/README.md).

New runs write outputs that should be identified by their manifest,
policy/config hashes, and seed ranges.

## License

This repository is distributed under the MIT License; see [LICENSE](LICENSE).
Before publishing, the copyright holder should confirm that all contributors
have authority to license their contributions under these terms.