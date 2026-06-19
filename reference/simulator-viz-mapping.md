# Simulators, visualization, mapping

## Local simulators — `cqlib.simulator`

```python
from cqlib.simulator import StatevectorSimulator, SimpleSimulator
```

### `StatevectorSimulator` (statevector_simulator.py:84)
```python
StatevectorSimulator(circuit, is_fusion=False, fusion_max_qubit=5,
                     omp_threads=0, fusion_th=15)
```
- `statevector()` → `{bitstring: complex}` full amplitudes
- `probs()` → `{bitstring: float}` all-qubit probabilities
- `measure()` → `{bitstring: float}` marginal over measured qubits
- `sample(shots=1024, is_sorted=False, is_raw_data=False, rng_seed=None)` → counts or raw

### `SimpleSimulator` (simple_simulator.py:34) — PyTorch-backed
```python
SimpleSimulator(circuit, device=None, dtype=None)
```
- `statevector(dict_format=True)`, `probs(dict_format=True)`, `measure(dict_format=True)`,
  `sample(shots=100, dict_format=True)`
- Measurement output reverses qubit order (Q1, Q0); supports gate fusion for big circuits.

Both take a `Circuit` object (build it per `circuits.md`). For **noisy** simulation, the
noise models are applied server-side via `platform.submit_job(..., noise=[...])` against a
simulator machine (see `platform.md`), not these local engines.

> Tip: for the small state vectors typical of single- and few-qubit work, CPU is usually
> faster than GPU (kernel-launch overhead dominates). Use local sim for zero-cost dry-runs
> before any paid hardware submit.

## Visualization — `cqlib.visualization`

```python
from cqlib.visualization import draw_text, draw_mpl, draw_histogram, draw_gplot
```
- `draw_text(circuit, qubit_order=None, line_width=None)` → ASCII/Unicode diagram string.
- `draw_mpl(circuit, title=None, filename=None, qubit_order=None, figure_styles=None,
  gate_styles=None, fonts=None, style='default')` → matplotlib Figure (saves if `filename`).
- `draw_histogram(histogram_data, title=None, bar_value_show=True, file_name=None,
  axis_label=None, interactive=False, fig_size=(6.4,4.8), legend=None)` → Figure of
  measurement outcomes (multi-series supported).
- `draw_gplot(machine_name, info=None, file_name=None, interactive=False, scale=1.0)` → QPU
  topology; `info ∈ ['T1','T2','gate_error','two_gate_error','Readout_Error']`.

(For pulse **waveform** plots use `GetPulse.create_and_get_waveform_diagram` — see `pulse.md`.)

## Mapping / transpilation — `cqlib.mapping`

```python
from cqlib.mapping import transpile_qcis
new_circuit, layout, swap_mapping, virtual_to_final = transpile_qcis(
    qcis_str, platform, initial_layout=None, objective='size', seed=None)
```
mapping.py:103-218. Maps logical QCIS to physical qubits with SWAP insertion.
`objective ∈ {'size' (min swaps), 'depth' (min depth), 'no_swap' (error if swaps needed)}`.
For single-qubit pulse work this is rarely needed; relevant for multi-qubit logical circuits
that must respect the chip's coupling graph.
