# Readout processing & QASM/QCIS utilities

Source: `cqlib/utils/laboratory_utils.py` (`LaboratoryUtils`).

```python
from cqlib.utils.laboratory_utils import LaboratoryUtils
lab = LaboratoryUtils(machine_name="gd_qc1")
```

A `query_experiment` payload (see `platform.md`) carries raw per-shot readout in
`resultStatus` plus a `probability` summary. Use these helpers to go from raw readout to
clean, readout-error-corrected probabilities.

## Readout → probabilities

- `readout_data_to_state_probabilities(result)` (laboratory_utils.py:173-202): raw readout
  outcomes → per-shot qubit-state lists (`True`=|1⟩, `False`=|0⟩).
- `readout_data_to_state_probabilities_whole(result)` (:205) and `_part(result)` (:218):
  whole-register vs partial-register variants.
- `original_onversion_whole/part(state01)` (:231/:258): outcome bookkeeping helpers.

## Readout-error correction

- `probability_calibration(result, laboratory, config_json=None)` (laboratory_utils.py:289-347):
  apply the readout-fidelity confusion-matrix correction. `config_json` defaults to a
  `download_config()` if not supplied.
- `probability_correction(probabilities)` (:350-375): clip to [0,1] and renormalize after
  calibration.

> Always report whether a probability is **raw** or **readout-corrected** — fidelity numbers
> depend on it. Correction can over/under-shoot; sanity-check against the uncorrected values.

## Language conversion & simplification

- `convert_qasm_to_qcis(qasm, qubit_map=None)` (:104-122) — OpenQASM → QCIS (auto-simplifies).
- `convert_qasm_to_qcis_from_file(...)` (:124).
- `convert_qcis_to_qasm(qcis)` (:148-158) — QCIS → OpenQASM.
- `simplify_qcis(qcis_raw)` (:160-171) — gate/sequence simplification; returns the original
  string if simplification fails (the rewrite rules are in `utils/const.py SIMPLIFY_RULE`).
- `assign_parameters(circuit, parameters, values)` (:41) — substitute parameter values into
  parametric circuits (this is what `submit_job(parameters=, values=)` uses internally).
- `get_coupling_map(config_json)` (:377) — extract the coupling graph from a config.

Also available: `cqlib.utils.simplify` and `cqlib.utils.pi_check` for QCIS cleanup and
angle normalization.
