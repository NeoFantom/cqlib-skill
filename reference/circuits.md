# Circuits & the QCIS language

Source: `cqlib/circuits/` (`circuit.py`, `gates/`, `parameter.py`,
`measure.py`, `barrier.py`). Import:

```python
from cqlib import Circuit, Parameter, Measure, Barrier, gates
```

You can program in two ways:
1. **Build a `Circuit` object**, then export `.qcis` to submit.
2. **Write a QCIS string by hand** (required for pulse-level instructions `PXY/PZ/PZ0`,
   which the `Circuit` gate API does not emit — see `pulse.md`).

## `Circuit` (circuit.py:49-57)

```python
Circuit(qubits, parameters=None)   # qubits: int (count) or list of ids
```

Properties: `qubits`, `num_qubits`, `parameters`, `circuit_data`, and **`qcis`** (export to
QCIS string, circuit.py:779-783).

Structure / IO methods:
- `append(instruction, qubits)` / `insert(instruction, qubits, index=None)`
- `barrier(*qubits)` / `barrier_all()` / `measure(qubits)` / `measure_all()`
- `depth()` → int
- `draw(category='text'|'mpl', qubit_order=None, **kwargs)`
- `assign_parameters(values, inplace=False)` → bound Circuit
- `copy()`, `as_str(qcis_compliant=False)`, `to_qasm2()`
- `Circuit.load(qcis)` (classmethod) → Circuit from a QCIS string

Gate-builder methods (each appends a gate; `IntQubit` = qubit index/id):
- 1Q non-param: `h x y z s sd t td x2p x2m y2p y2m`
- 1Q param: `rx(q,θ) ry(q,θ) rz(q,θ) rxy(q,φ,θ) xy(q,θ) xy2p(q,θ) xy2m(q,θ)
  u(q,θ,φ,λ) i(q,t)`
- 2Q: `cx cy cz crx(c,t,θ) cry cry crz swap fsim(q1,q2,θ,φ)`
- 3Q: `ccx(c1,c2,t)`

## Gate set (gates/) and QCIS-native vs decomposed

**QCIS-native** instructions (emitted directly): single-qubit `X Y Z H S T X2P X2M Y2P Y2M`,
parametric `RX RY RZ XY XY2P XY2M RXY I`, two-qubit `CZ FSIM`, plus `M` (measure) and `B`
(barrier). Qubits are written `Q0 Q1 ...`.

**Decomposed** to native on export (not hardware-primitive): `CX→H,CZ,H`, `CY`, `U`, `SWAP`,
`CCX`, `CRX/CRY/CRZ`. The exact decompositions and the QASM↔QCIS rewrite tables live in
`utils/const.py` (`qasm2qcis`) and the gate classes.

> The meaningful native single-qubit primitives are **X2P, X2M, Y2P, Y2M**
> (π/2 rotations) plus virtual **RZ**; a logical `H` is normally `Y2M; RZ π` or similar
> (const.py `qasm2qcis['single_gate']['h']`). When you author a *custom* H you bypass this
> and emit a `PXY` pulse line — see `pulse.md`.

## Parameters (parameter.py:31-49)

```python
p = Parameter("theta")        # wraps a sympy symbol
expr = p1 + 2*p2              # arithmetic → Parameter; lazy
```
`+ - * / **` and `.exp()` compose; bind with `Circuit.assign_parameters(...)` or
`Parameter.value(params_dict)`. For batch hardware runs, pass `parameters` + `values` lists
to `platform.submit_job(...)` (see `platform.md`).

## QCIS quick syntax

- One instruction per line, e.g.:
  ```
  X2P Q0
  Y2M Q0
  RZ Q0 1.5708
  CZ Q0 Q1
  M Q0
  ```
- `M` measures; multiple `M` lines list the measured qubits (order matters for readout).
- `B q0 q1 ...` is a barrier / alignment marker.
- `I q t` is an idle of duration `t` (in the pulse templates, used for padding).
- Pulse-level lines `PXY / PZ / PZ0` carry numeric waveform fields — see `pulse.md`.
- Validate any hand-written QCIS with `platform.qcis_check_regular(qcis)` (free) before
  paying to run it.
