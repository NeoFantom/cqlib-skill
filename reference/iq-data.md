# Raw IQ data — `data_type="EVENT_IQ"`

By default cqlib's `main` branch does **not** return raw IQ data. The official temporary
method (《cqlib获取原始IQ数据方法》, 2026-06) adds a `data_type` parameter to `submit_job`.
This skill ships an **edit-free runtime patch** that implements the same thing — preferred
because a pip-managed or auto-updated cqlib checkout would clobber an in-place edit on every
upgrade. Migrate to native support when the official SDK ships it.

## Use the patch (recommended)

```python
from helpers.iq_patch import enable_iq, parse_event_iq, iq_centroid, p1_from_iq
enable_iq()   # idempotent; call once after cqlib is importable

qcis = "X2P Q0\nX2P Q0\nM Q0"
qid = platform.submit_job(qcis, data_type="EVENT_IQ")   # PAID — see credits.md
result = platform.query_experiment(qid)
I, Q = parse_event_iq(result[0]["Event_IQ"])
```

The patch injects `{"dataType": data_type}` into the submit request and is a no-op when
`data_type` is omitted/`None` (identical to stock behavior). Implementation +
parse/classify helpers: `helpers/iq_patch.py`.

## The official manual edit (equivalent, for reference)

In `cqlib/quantum_platform/base.py`, `BasePlatform.submit_job`:
1. add parameter `data_type: str | None = None` to the signature;
2. add `"dataType": data_type` to the `data` dict it sends.
Then restart the kernel / re-import cqlib. (We do this at runtime instead — see above.)

## Return structure (per the official doc)

A result payload with IQ looks like:
```python
[{'Event_IQ': '[[11311021, 11793311, 12045231, ...], [9403742, 10577757, 9982341, ...]]',
  'measureQubitList': ['Q0'],
  'dataType': 'EVENT_IQ',
  'experimentTaskId': '2067620440779788289',
  'runStatus': 2}]
```
`Event_IQ` is a **string** of a 2D list; parsed it is `[[I0, I1, ...], [Q0, Q1, ...]]` —
one (I, Q) pair per shot. `parse_event_iq()` returns `(I, Q)` float arrays.

## Center drift & classification discipline (official guidance)

The cloud runs a readout-calibration optimization roughly every 30 minutes, so the IQ-blob
**center coordinates drift**. Therefore:

- **Re-prepare |0⟩ and |1⟩ states by day / as needed** and recompute their IQ centroids
  (`iq_centroid`, = mean of each cloud's I and Q). Use these *fresh* centers to classify the
  unknown state's shots. **Do not reuse stale centers across calibration epochs.**
- Classify each shot to its nearest center (`classify_shots`) and get the |1⟩ population
  (`p1_from_iq`). For richer analysis (distributions, separation/SNR, soft assignment) work
  directly with the `(I, Q)` arrays.

Accounting tie-in: a |0⟩/|1⟩ center re-measure is itself a paid submission — fold it into
your credit accounting (`credits.md`). Cross-check the calibration epoch against the config's
top-level `calibrationTime` (from `download_config()`) so you know whether your centers are
still valid.
