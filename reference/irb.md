# IRB — Interleaved Randomized Benchmarking

Source: `cqlib/benchmark/irb.py`. All public names are **module-level
functions** (not a class), exported via `cqlib.benchmark.irb` (`__init__` does
`from .irb import *`). Import:

```python
from cqlib.benchmark import irb
# or: from cqlib.benchmark.irb import build_1q_templates, bind_1q_target, run_1q_irb, fit_1q_irb, ...
```

IRB measures the fidelity of **one target gate** by comparing a reference RB decay to an
interleaved decay (common use: measuring a single-qubit gate's fidelity). Theory the module fits:
`p_target = p_int / p_ref`, then `F_1q = (1 + p_target)/2`, `F_2q = (1 + 3·p_target)/4`.

`PLACEHOLDER = "CUSTOM_TARGET_QCIS_LINE"` (irb.py:49) is the token an interleaved template
reserves for your target gate's QCIS — `bind_*_target` substitutes your real pulse line
there. **This is how a custom-pulse gate gets benchmarked**: build templates → bind your
`PXY ...` pulse string into the placeholder → run → fit.

## 1Q workflow (irb.py)

```python
build_1q_templates(qubit, m_list, target, k, *, seed=2026,
                   placeholder=PLACEHOLDER, max_tries=200)        # :529
    -> (ref_templates, int_templates, metadata)
bind_1q_target(int_templates, target_qcis, *, placeholder=PLACEHOLDER)   # :634 -> list
run_1q_irb(ref_circuits, int_templates, target_qcis, *, platform,
           num_shots=100, max_wait_time=600, exp_prefix="1qirb",
           print_every=20, placeholder=PLACEHOLDER)              # :709 -> dict (PAID)
fit_1q_irb(results, m_list, *, sigma_floor=1e-3, is_show=False,
           qubit="Q0", target_name="CUSTOM")                     # :849 -> dict
```
- `m_list`: Clifford sequence lengths (the RB x-axis), e.g. `[1,2,4,8,...]`.
- `target`: which gate the interleaved branch benchmarks.
- `k`: number of random sequences per length.
- `fit_1q_irb` returns `m_data`, `ref_mean/sem`, `int_mean/sem`, `reference_fit`,
  `interleaved_fit`, and `target_gate_fidelity`.
- Lower-level pieces if you orchestrate runs yourself: `run_1q_batch` (:678),
  `fit_1q_branch` (:742), `estimate_1q_irb` (:790), `print_1q` (:917). Gate-model helpers:
  `native_1q` (:443), `unitary_1q` (:453), `qcis_1q(qubit, gate)` (:467).

## 2Q workflow (irb.py)

```python
build_2q_templates(q0, q1, m_list, target, k, *, seed=2026,
                   placeholder=PLACEHOLDER, max_tries=200)        # :1129
bind_2q_target(int_templates, target_qcis, *, placeholder=PLACEHOLDER)   # :1237
run_2q_irb(ref_circuits, int_templates, target_qcis, *, platform,
           num_shots=100, ..., exp_prefix="2qirb", ...)          # :1310 (PAID)
fit_2q_irb(results, m_list, *, sigma_floor=1e-3, is_show=False,
           q0="Q0", q1="Q1", target_name="CZ")                   # :1445 -> dict
```
`target` is `"CZ"` or `"CNOT"`. `bind_2q_target` supports `{q0}`/`{q1}` substitution in
`target_qcis`. Helpers: `qcis_2q(q0,q1,target)` (:1048), `run_2q_batch` (:1279),
`fit_2q_branch` (:1343), `estimate_2q_irb` (:1386), `print_2q` (:1514).

## Plotting

`plot_irb(...)` (irb.py:306) renders the reference vs interleaved decay fit. `fit_*` take
`is_show=True` to plot inline.

## Cost & discipline

`run_*_irb` submit many circuits (≈ `len(m_list) × k × 2` branches) to **real hardware** —
this is one of the more expensive operations here. Estimate and authorize before running
(see `credits.md`), keep `num_shots` modest for smoke runs, and reconcile per
`experimentTaskId` after. Known pitfall: the decay fit can be unstable when the SPAM
parameter is left free — refit (or fix it) if the fidelity comes out noisy.
