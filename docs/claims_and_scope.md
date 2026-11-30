# Claims and scope standards

1. Jacobian validation: the 5e-17 figure is the numerical error between the analytic and finite-difference Jacobians. It validates the linearized coefficients, not physical position accuracy.
2. Physical fidelity of the linearized J2 model is reported as the measured envelope against full nonlinear two-body-plus-J2 integration, at the tested offsets only: about 0.36 m at 10 m, 3.6 m at 100 m, and 37 m at 1,000 m relative offset, for one orbit with the stated geometry. The envelope is not a bound at other offsets.
3. The comparison is against full nonlinear two-body-plus-J2 integration. It is a more accurate model, not reality. It excludes drag, third-body effects, and any J2 coefficient uncertainty.
4. cw_j2 runs evaluate the shield under intentional model mismatch: the environment uses full nonlinear J2 acceleration, and the shield's drift model is CW-only in all runs; cw_j2 runs therefore evaluate the shield under mismatch between full nonlinear J2 dynamics in the environment and the CW prediction in the shield. Every cw_j2 table header states: "Shield drift model: CW-only. Environment truth: full nonlinear J2 acceleration. The shield operates under model mismatch in this table."
5. Equal-ballistic-coefficient cases are not physical drag results. They may appear only as a code-path identity test confirming identical inputs give zero relative acceleration, and never in a results table.
6. Valid truth_model values are "cw" and "cw_j2" only. "cw_j2_drag" is not a valid identifier; drag is blocked until ballistic coefficients are sourced.
7. The atmosphere values remain marked secondary; primary verification pending.

## Open parameters

The following inputs remain unresolved. They are listed here so a
reader can see what is official, what was only explored, and what would
be needed to source each one. **No value in this section is a validated
physical parameter, an accepted safety threshold, or a reason to change
the official configuration.**

### `sigma_miss_m` (null, unsourced)

The official configuration (`configs/sac_unshielded.yaml`) keeps
`safety_geometry.sigma_miss_m` as `null` with a `PLACEHOLDER` comment.
`k_sigma` is also marked `PLACEHOLDER` (the file currently stores the
numeric value `3.0` only as that placeholder). The documented
conditional radius is `d_safe = R_hbr + k_sigma * sigma_miss`, with
`R_hbr = 10 m`. Because `sigma_miss_m` is null, that formula is not
evaluated and no uncertainty-derived radius is available.

To source this input, provide everything requested in
[docs/task1_sigma_request.md](task1_sigma_request.md): a defined
one-sigma relative-position uncertainty at closest approach (quantity,
axes, and convention); an acceptable source (orbit-determination
accuracy, tracking-data covariance, or a published CDM sample with
provenance); a justified `k_sigma` from a risk-acceptance owner or
cited policy; and the acceptance test
`h(x0) = ||r0||^2 - d_safe^2 >= 0` on every configured training start
in the `[67.0, 67.5] m` band. Until those are available, leave the
uncertainty and multiplier as `PLACEHOLDER`. That request document
proposes no value.

`results/task1_sigma_investigation_20261016/` (16 Oct 2026, diagnostic)
found that a local copy of the ESA Kelvins training archive validated
(size 87,718,091 bytes and SHA-256
`68362fe5629cc80f17291f2d73f733bf4e922675e37b91a8ee79afadb46f3edc`
matched the expected digest; 162,634 data records). It did **not**
calculate or accept a `sigma_miss`, and it derived no `d_safe`. The
investigation remained blocked on an unspecified per-event CDM-row
selection rule, on whether the relative-position components and
`miss_distance` share an epoch and frame, and on the absence of a
justified cross-object error-correlation assumption. Dataset-wide
scalar-versus-component-norm discrepancies were recorded as a
diagnostic only and were not treated as uncertainty samples. This
summary does not repeat those event-level figures as results.

`results/sigma_miss_shield_sweep_20261017/` (17 Oct 2026, diagnostic)
then screened trial `sigma_miss` values of 100, 250, 500, 1,000, 1,500,
and 2,000 m through the conditional formula, holding the placeholder
`k_sigma = 3`. Under that purely algebraic mapping, every candidate
produces a `d_safe` well above the 67 m minimum training start, so
`h(x0) < 0` for every configured start (`conservative_minimum_initial_h`
from −91,611 to −36,115,611 m²). No closed-loop shield run was
performed with those candidates; the shield runner does not consume
`sigma_miss` directly. The same report notes that, if `R_hbr = 10 m`
and `k_sigma = 3` were held fixed, a necessary initial-condition bound
would be `d_safe <= 67 m`, hence `sigma_miss <= 19 m`. That is only a
geometric compatibility remark for the configured start set. It is
**not** an uncertainty estimate, **not** an accepted value, and **not**
a reason to set `sigma_miss_m` in the official config.

### `d_safe` (exploratory only)

No official `d_safe` is derived or accepted. Sweep values used in
comparisons and start-state checks — 30, 40, 50, 60, and 67 m — are
labelled `PARAMETER-SWEEP d_safe = X m (not a derived safe radius)`.
They are not physical safety thresholds. The config entry
`d_safe_legacy_unused_m: 106.7` is retained only as an unused legacy
environment-constructor value; it is not used by the shield and is not
computed from the uncertainty formula.

In the official post-hoc comparisons
(`results/shield_comparison_20261014/` and
`results/shield_comparison_cw_vs_j2_20261014/`), every one of the 2,000
shield-on episodes at 40 m and 67 m, under both CW and CW+J2 truth,
became infeasible. The shield therefore operated only in its
infeasible regime, with the unproven heuristic backup. Later
feasibility pilots at additional radii and at lower CBF gains either
stayed infeasible or passed the policy action through unchanged. Those
pilots are exploratory and do not validate any `d_safe`.

Once a sourced `sigma_miss` and justified `k_sigma` exist, the
acceptance test in [docs/task1_sigma_request.md](task1_sigma_request.md)
is required before any derived radius can be considered.

### Drag ballistic coefficients (excluded)

`perturbations.chief_ballistic_coeff_m2_per_kg` and
`deputy_ballistic_coeff_m2_per_kg` are `null` placeholders. Official
comparisons blocked the CW+J2+drag condition with the recorded reason
`drag ballistic coefficients and atmosphere settings not sourced;
PLACEHOLDER`. Valid `truth_model` values remain `"cw"` and `"cw_j2"`
only. Equal-ballistic-coefficient identity tests are not physical drag
results and must not appear in a results table.

To source these inputs, provide object mass, cross-sectional area, and
drag coefficient for both chief and deputy, each with a source, plus
any atmosphere or storm-profile values that a drag case would use. The
atmosphere reference values already in the config remain marked
secondary; primary verification against the cited book is pending, and
the storm profile (`peak_factor`, `rise_s`, `decay_s`) is still a
placeholder. Until those are sourced, drag comparisons stay excluded.
