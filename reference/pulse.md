# Pulse — GetPulse, calibration, custom waveforms, QCIS pulse instructions

Source: `cqlib/utils/get_pulse.py` (`GetPulse`) and `utils/const.py`
(QCIS pulse templates, gate phases). This is where pulse-level control lives: you author
pulse-level QCIS, not just logical gates.

```python
from cqlib import GuoDunPlatform
from cqlib.utils.get_pulse import GetPulse
platform = GuoDunPlatform(login_key=KEY, machine_name="gd_qc1")
gp = GetPulse(platform)        # calls platform.download_config() in __init__ (free)
```
`GetPulse.__init__` requires `platform.machine_name` and caches the config in `gp.config`
(get_pulse.py:37-56).

## Electronics → sample rates (get_pulse.py:45-56)

`electronicType` from config decides AWG sample rates:

| electronicType | `xy_sample_rate` | `z_sample_rate` |
|---|---|---|
| EZQ1.0 | 2e9 (2 GSa/s) | 2e9 |
| EZQ2.0 / EZQ2.1 | 5e8 (0.5 GSa/s) | 1e9 (1 GSa/s) |

`length` in pulse calls is **nanoseconds**; sample count = `int(length * sample_rate * 1e-9)`
(get_pulse.py:400). Also `get_channel_sample_rate("XY"|"Z")` (get_pulse.py:746-767).

## Reading native-gate calibration

`get_gate_pulse_parameter(gate, qagent)` → dict (get_pulse.py:58-124).

- **Single-qubit XY gates** `gate ∈ {X2P, X2M, Y2P, Y2M}` (the `GATE_PHASES` keys):
  returns `qubit, qubit_channel="xy", wave_class="0", length, amplitude, phase, drag_alpha,
  extra_param, frequency` where `frequency = drive_detune + f01`. The four gates differ
  **only** in `phase` (X2P=0, X2M=π, Y2P=π/2, Y2M=−π/2; const.py GATE_PHASES). This is the
  starting point for designing a custom single-qubit gate: read X2P's params, then reshape
  amplitude/length/drag to build, e.g., a direct H.
- **`gate="CZ"`, `qagent`=coupler**: returns the full two-qubit detune+CZ parameter set
  (qubit0/qubit1 detune amplitudes, dynamic phases, cz_length/amplitude, paddings, mappers).

Template for emitting these as QCIS: `get_gate_pulse_qcis_template(gate)` (get_pulse.py:174-195).

## QCIS pulse instructions (const.py:158-174) — how a custom pulse is submitted

A custom pulse is a QCIS line filled from the parameter dict. **Single-qubit (PXY):**
```
PXY {qubit} {wave_class} {length} {amplitude} {frequency} {phase} {drag_alpha} {extra_param}
```
**Two-qubit / CZ (coupler) template** (`GATE_PULSE_QCIS_TEMPLATE_COUPLER`) uses `B`
(barrier), `I` (idle/padding, ns), `PZ` (Z pulse), `PZ0` (coupler Z pulse), and `RZ`
(virtual-Z dynamic-phase correction) on qubit0, qubit1, and the coupler. The full template:
```
B {qubit0} {qubit1} {coupler}
I {qubit0} {pad_time_left}
PZ {qubit0} {detune_wave_class} {detune_length} {qubit0_detune_amplitude} {qubit_call_mapper} {detune_extra_param}
I {qubit0} {pad_time_right}
RZ {qubit0} {qubit0_dynamic_phase}
... (mirror for qubit1) ...
I {coupler} {pad_time_left}
PZ0 {coupler} {detune_wave_class} {detune_length} {coupler_detune_amplitude} {coupler_off_call_mapper} {detune_extra_param}
I {coupler} {coupler_detune_longer_left}
PZ {coupler} {cz_wave_class} {cz_length} {cz_amplitude} {coupler_call_mapper} {cz_extra_param}
I {coupler} {coupler_detune_longer_right}
I {coupler} {pad_time_right}
B {qubit0} {qubit1} {coupler}
```
Mnemonics: **PXY** = shaped XY drive; **PZ** = Z (flux) pulse; **PZ0** = coupler Z pulse;
`wave_class` selects the envelope (see "wave types" below); `frequency`/`phase`/`drag_alpha`
shape the XY carrier; `call_mapper` (0/1) toggles hardware ZPA calibration mapping.

> Note: shaping amplitude / phase / DRAG yourself is the point of pulse-level control. If you
> are building a gate to a spec that requires an *original* waveform (e.g. a competition or a
> custom-calibration deliverable), author the envelope yourself rather than re-emitting the
> platform's stock composite gate.

## Wave types & generating Z samples

`get_z_amp_samples(qagent, wave_type, length, amplitude, call_mapper, wave_params=None)` →
list of samples (get_pulse.py:358-462).

- `wave_type`: **0 = Cosine** (raised-cosine, no extra params), **1 = Flattop** (needs
  `edge` ns), **2 = Slepian** (needs `[thf, thi, lam2, lam3]`).
- `length` ns → samples via `z_sample_rate`.
- `call_mapper`: `0` returns the bare envelope; `1` maps through hardware calibration —
  `f01_shift_2_detune` for a qubit, `coupler_strength_2_zpulse_amp` for a coupler.
- Envelope math (for offline simulation) is in the private static helpers
  `_cosine_samples` / `_flattop_samples` (erf-based, with optional DRAG) / `_slepian_samples`
  (get_pulse.py:965-1093). Note the public method returns **magnitudes** (`abs(s)`).

## Frequency ↔ Z-amplitude calibration mappers

All vectorized (accept scalar / list / np.ndarray) and **range-checked** against hardware
limits (raise `ValueError` out of range):

- `f01_shift_2_detune(qubit, d_f01)` → ZPA amplitude needed for a given f01 shift
  (get_pulse.py:260-304).
- `detune_2_f01_shift(qubit, dtn)` → f01 shift produced by a Z amplitude (get_pulse.py:306-356).
  Model: `f01_shift = (max_f01 - fah)*sqrt|cos(π·kf·(dtn - bias_offset))| + fah - f01`.
- `coupler_strength_2_zpulse_amp(coupler, g)` / `zpulse_amp_2_coupler_strength(coupler, amp)`
  — interp1d over calibration tables (get_pulse.py:526-655).

## Per-qubit / per-coupler getters

- `get_qubit_f01(qubit)` / `get_qubit_fah(qubit)` (get_pulse.py:466-504).
- `get_qubit_f01_range(qubit)` → `(f01_min, f01_max)` via ZPA sweep (get_pulse.py:657-708).
- `get_qagent_workbias(qagent)` (get_pulse.py:506-524).
- `get_qagent_zbias_amp_range(qagent)` → valid ZPA `(min, max)`; EZQ1.0 clips to [-1,1],
  EZQ2.x is `[-1-workbias, 1-workbias]` (get_pulse.py:710-744).
- `get_coupler_label(q0, q1)` / `get_coupler_adjacent_qubits(coupler)` /
  `get_coupling_strength_range(coupler)` (MHz) (get_pulse.py:197-258).
- `_validate_qagent(qagent)` → `'qubit'`/`'coupler'`, rejects disabled/unknown
  (get_pulse.py:769-805). Qubits start `Q`, couplers start `G`.

## Visualizing the compiled waveform

`create_and_get_waveform_diagram(circuit, is_show=True, max_retries=10, file_name=None,
is_verify=True)` (get_pulse.py:126-172): submits the circuit for waveform generation, polls
the URL, downloads the pickled plot, renders it (plotly, opens browser if `is_show`, saves
`<file_name>.html` if given), and returns the URL. GuoDun only (TianYan raises). Free of
shot cost (it generates the waveform, not a shot-based experiment) but still a server job —
confirm before relying on it heavily.

## config dict shape (what download_config returns; consumed above)

Key paths used by GetPulse (verify field presence against your live config):
- `electronicType`, `disabledQubits`, `disabledCouplers` (comma-joined strings)
- `overview.qubits`, `overview.couplers`, `overview.coupler_map`
- `gatePulseParameter.single_parameter[QUBIT]` → `length, amplitude, drag_alpha,
  extra_param, drive_detune`
- `gatePulseParameter.pulse_parm` → `f01[Q]`, `fah[Q]`, `workbias_shift[QAGENT]`,
  `zbias2f01_mapper[Q] = [max_f01, bias_offset, kf]`
- `gatePulseParameter.cz_parameter[COUPLER]` → CZ params + `coupler_strength`, `zpulse_amp`
  tables
- `twoQubitGate.czGate['coupling strength']` → `qubit_used`, `param_list`
- top-level `calibrationTime` + per-item `update_time` (authoritative calibration epoch).
