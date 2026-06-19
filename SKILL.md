---
name: cqlib
description: >-
  Router + reference for cqlib, the QuantumCTek (国盾) quantum-cloud SDK. Invoke whenever the
  task touches the 国盾 cloud platform or its SDK: connecting / logging in (GuoDunPlatform /
  ezQgd), building or submitting QCIS circuits, submit_job / query_experiment, reading chip
  calibration (download_config), designing or emitting custom pulses (GetPulse, PXY/PZ/PZ0,
  X2P/Y2M/CZ, DRAG, Z-amplitude mapping), waveform diagrams, IRB / randomized benchmarking,
  the local simulators, readout / probability correction, QASM<->QCIS, getting raw IQ data
  (EVENT_IQ / data_type), or accounting for 机时 / 积分 / credit consumption. Do not answer
  cqlib questions from memory — read the matching reference file first, and cross-check
  against your local cqlib checkout when it matters.
---

# cqlib — QuantumCTek (国盾) cloud SDK skill

`cqlib` is the open-source Python SDK for the QuantumCTek / 国盾 quantum cloud
(`quantumctek-cloud.com`). The authoritative source is the SDK repo
(<https://gitee.com/cq-lib/cqlib>); the ReadTheDocs site
(<https://cqlib.readthedocs.io/>) is a Sphinx build of that same repo — **read the source,
don't scrape the web.** Keep a local checkout so you can verify signatures.

This skill is a **router**. Read this file, then open the one reference doc that matches the
capability you need. Each reference is grounded in real signatures from the SDK with
`file:line` citations. cqlib is Apache-2.0; everything here is independent documentation and
helper code about it.

## Hard rules (read before doing anything that costs money)

1. **Never spend credits without explicit, current authorization from the user.** Submitting
   a job to a real machine spends 机时/积分 (real money). Authorization is per-grant, not
   standing. See `reference/credits.md`.
2. **You cannot trust the balance endpoint for real-time accounting** — it lags by hours.
   The only real-time truth is the per-task charge in the integral-change record, keyed by
   `experimentTaskId`. **Track spend by accumulating each task's cost as you go**, then
   reconcile against the change record. See `reference/credits.md`.
3. **`download_config()` is free** (read-only, no charge). Use it freely to read calibration.
4. **Dry-run first**: validate QCIS (`qcis_check_regular`), simulate, and estimate cost
   before any paid submission.
5. **Don't edit your cqlib checkout in place** if it's pip-managed or auto-updated — an
   upgrade will clobber the change. To extend the SDK at runtime (e.g. the IQ patch),
   monkey-patch from your own code. See `helpers/iq_patch.py`.

## Capability map — which reference to open

| You need to…                                                    | Read |
|-----------------------------------------------------------------|------|
| Connect / log in, submit circuits, query results, read config, machine list, waveform URLs | `reference/platform.md` |
| Read chip calibration, design **custom pulses**, X2P/Y2M/CZ params, DRAG, Z-amp↔detune/freq mapping, waveform diagrams | `reference/pulse.md` |
| Build circuits with the `Circuit` API, gate set, the **QCIS language** itself | `reference/circuits.md` |
| Run **IRB / interleaved RB**, 1Q & 2Q | `reference/irb.md` |
| Simulate locally; draw circuits / histograms / topology; map logical→physical qubits | `reference/simulator-viz-mapping.md` |
| Convert readout → probabilities, readout-error correction, QASM↔QCIS, simplify QCIS | `reference/readout-utils.md` |
| Get **raw IQ data** (`EVENT_IQ`) for state classification | `reference/iq-data.md` + `helpers/iq_patch.py` |
| Account for **credit / 机时 / 积分** consumption | `reference/credits.md` |

## 30-second mental model

```
GuoDunPlatform(login_key, machine_name="...")      # auth + REST client  (platform.md)
   ├─ download_config()        # free: full chip calibration dict
   ├─ qcis_check_regular(qcis) # free: validate a circuit
   ├─ submit_job(circuit=...)  # PAID on real HW: returns query_id(s)
   └─ query_experiment(qid)    # poll results -> probability / counts / IQ
GetPulse(platform)             # everything pulse-level            (pulse.md)
   ├─ get_gate_pulse_parameter(gate, qagent)   # native gate calibration
   ├─ get_z_amp_samples(...) / f01_shift_2_detune(...) / coupler_strength_2_zpulse_amp(...)
   └─ create_and_get_waveform_diagram(circuit) # render the compiled waveform
Circuit(...) / QCIS string     # the program you submit            (circuits.md)
cqlib.benchmark.irb            # 1Q/2Q IRB build→bind→run→fit       (irb.md)
cqlib.simulator                # StatevectorSimulator / SimpleSimulator
```

Custom pulses are submitted as QCIS pulse instructions (`PXY`, `PZ`, `PZ0`) — the templates
and every field are documented in `reference/pulse.md`. This is where pulse-level control
lives: you hand-author the waveform parameters, not just logical gates.

## Using this skill

Drop the `cqlib/` directory into your agent's skills folder (for Claude Code:
`.claude/skills/cqlib/`). The agent reads `SKILL.md` first, then the capability-scoped
reference it needs. The `helpers/` module is importable Python (the IQ patch + parsing).
Supply your API token via the `QCTEK_KEY` environment variable — **never hard-code a key**.
`file:line` citations target the upstream SDK; line numbers can drift between SDK versions —
treat them as starting points and confirm against your checkout.
