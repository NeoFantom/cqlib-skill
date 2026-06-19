# Platform — connect, submit, query, config

Source: `cqlib/quantum_platform/base.py` (`BasePlatform`) and
`guodun.py` (`GuoDunPlatform`, the 国盾 subclass). Import:

```python
from cqlib import GuoDunPlatform, QuantumLanguage   # cqlib/__init__.py
```

`GuoDunPlatform` only sets endpoint constants + overrides a few methods; all the real logic
lives in `BasePlatform`. Domain `quantumctek-cloud.com`, login `/api-uaa/oauth/token`
(guodun.py:29-57).

## Construction & auth

```python
GuoDunPlatform(login_key: str, auto_login: bool = True, machine_name: str = None)
```
base.py:95-110. `login_key` = the API Token from the web personal center. With
`auto_login=True` it calls `login()` in `__init__`. `machine_name` is the chip code, e.g.
`"gd_qc1"`. **Never hard-code the key** — load it from the `QCTEK_KEY` environment variable
(or your own secret store).

- `login(timeout=60)` → access_token; sets `self.access_token` (base.py:112-133).
- `set_machine(machine_name)` (base.py:135-142).
- Token auto-refresh: `_send_request` retries and re-logins on HTTP 401 (base.py:604-688).

### WAF gotcha (field-learned)
The cloud's WAF (天翼云) can reject a bare `python-requests` User-Agent on some GETs (405).
If you build a raw client, set a browser-like `User-Agent` (monkey-patching
`requests.Session.request` to inject one works). For direct-connect through a proxy env, use
a session with `trust_env = False` (equiv. `curl --noproxy '*'`).

## Free / read-only calls (no credit cost)

- **`download_config(read_time=None, machine=None)`** → full calibration dict
  (base.py:431-456). The single most useful free call: f01, anharmonicity, gate pulse
  params, coupler maps, ZPA mappers, disabled qubits/couplers, `electronicType`,
  `calibrationTime`. `read_time` format `yyyy-MM-dd HH:mm:ss` (only "latest" is served; no
  history). This is what `GetPulse` consumes — see `pulse.md`.
- **`qcis_check_regular(qcis_raw)`** → `True`/`False` (base.py:458-476). Validate a QCIS
  string against the machine before paying to run it. **Always dry-run this first.**
- **`query_quantum_computer_list()`** → table of machines with `status`
  (running/calibration/under maintenance/off-line) and `isToll` (free/paid)
  (base.py:500-539).
- **`get_machine_config(params)`** → QPU topology, no auth needed (base.py:589-602).
- **`get_experiment_circuit(query_id)`** → `{qcis, mapQcis, computerQcis}`: user circuit,
  compiled circuit, and the actual circuit sent to hardware (base.py:478-498). Great for
  seeing how your QCIS was transpiled.

## Submitting jobs (PAID on real hardware)

```python
submit_job(circuit=None, exp_name="", parameters=None, values=None,
           num_shots=12000, lab_id=None, exp_id=None,
           language=QuantumLanguage.QCIS, version="1", is_verify=True, **kwargs)
```
base.py:272-378. Returns query_id(s) on success, `0` on failure.

- `circuit`: a QCIS **string** (single circuit) or a **list of strings** (batch). A string
  is wrapped to a 1-element list internally (base.py:329-330).
- **Batch limits** (base.py:289-298, enforced server-side):
  - ≤50 circuits: `num_shots` ≤ 100000, ≤15 measured qubits.
  - 51–100 circuits: `num_shots` ≤ 50000, ≤30 measured qubits.
  - 101–600 circuits: `num_shots` ≤ 10000, measured qubits ≤ all available.
- `parameters` / `values`: for parametric circuits — lists aligned with `circuit`; values
  are substituted via `LaboratoryUtils.assign_parameters` (base.py:346-358).
- `is_verify`: server-side circuit verification. Submit with `is_verify=False` only for
  circuits you have already validated yourself (e.g. pulse-level QCIS).
- `**kwargs`: `noise=[{...}]` or `quantum_state=...` — **simulator-only** noise models
  (bit-flip / phase-flip / depolarizing / decoherence), documented at base.py:180-222.
- Re-run by id: pass `circuit=None` + `exp_id=...` (base.py:334-345).

The lower-level split (rarely needed): `create_lab(name, remark)` →
`save_experiment(lab_id, circuit, ...)` → `run_experiment(exp_id, num_shots, is_verify)`
(base.py:144-269). `submit_job` is the one-shot convenience over these.

> **Cost is NOT returned by submit_job.** You must account for it yourself — see
> `reference/credits.md`. Confirm scope with the user and state what you uploaded.

A small wrapper that submits, polls each query id, and returns `(qids, payloads)` is worth
writing once; the SDK doesn't ship one.

## Getting results

```python
query_experiment(query_id, max_wait_time=120, sleep_time=5)
```
base.py:399-429. `query_id` is a str or list (≤50). Polls until all results are ready or
times out (raises `CqlibRequestError` on timeout). Returns a list of result payloads.

A normal result payload carries `probability` (e.g. `{"0": .., "1": ..}`), `resultStatus`
(raw per-shot readout), `measureQubitList`, `experimentTaskId`, `runStatus`. Convert raw
readout → probabilities and apply readout-error correction with `LaboratoryUtils` — see
`readout-utils.md`. With the IQ patch, the payload also carries `Event_IQ` — see
`iq-data.md`.

## Job control

- `re_execute_task(query_id=None, lab_id=None)` — resubmit a prior run (guodun.py:61-93,
  casts ids to int).
- `stop_running_experiments(query_id=None, lab_id=None)` — terminate
  (guodun.py:95-126).

## Waveform diagrams (GuoDun only)

- `create_waveform_data(circuit, circuit_name=None, is_verify=True)` → query_id
  (guodun.py:128-160).
- `query_waveform_data(query_id)` → a download URL of the pickled waveform
  (guodun.py:162-176).

These are easier to use via `GetPulse.create_and_get_waveform_diagram(circuit)` which
submits, polls, downloads, and plots in one call — see `pulse.md`.
`TianYanPlatform` does **not** support waveform diagrams.

## Endpoint reference (for raw-curl / debugging — guodun.py:29-57)

| Purpose | Path |
|---|---|
| login | `POST /api-uaa/oauth/token` |
| machine list | `/experiment/sdk/quantumComputer/list` |
| machine config | `/experiment/sdk/quantumComputer/config` |
| download config | `/experiment/sdk/experiment/download/config/{machine}` |
| qcis verify | `/experiment/sdk/experiment/qcis/rule/verify` |
| submit & run | `POST /experiment/sdk/experiment/temporary/save` |
| query result | `POST /experiment/sdk/experiment/result/find` |
| get circuit by task ids | `/experiment/sdk/experiment/getQcis/by/taskIds` |
| resubmit / discontinue | `/experiment/sdk/experiment/resubmit` · `/discontinue` |
| waveform create / get | `/experiment/sdk/generateWaveformDiagram` · `/getWaveformDiagram` |

Auth header on every call: `Authorization: Bearer <token>` **and** `basicToken: <token>`
(base.py:678-681). Credit endpoints live under a different service (`/api-user`) — see
`credits.md`.
