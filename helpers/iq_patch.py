"""
Runtime patch: add ``data_type`` support to cqlib's ``submit_job`` so the platform
returns raw IQ data (``data_type="EVENT_IQ"``), plus helpers to parse/classify it.

Why a runtime patch instead of editing ``base.py`` (as the official note suggests):
a pip-managed or auto-updated cqlib checkout would clobber any in-place edit on the next
upgrade. Monkey-patching from your own code is edit-free and survives upgrades. When the
official SDK ships native support, delete this file and pass ``data_type`` directly.

Usage
-----
    from helpers.iq_patch import enable_iq, parse_event_iq
    enable_iq()                       # idempotent; call once after importing cqlib
    qid = platform.submit_job("X2P Q0\\nX2P Q0\\nM Q0", data_type="EVENT_IQ")
    result = platform.query_experiment(qid)
    I, Q = parse_event_iq(result[0]["Event_IQ"])

Mechanism (matches the official patch exactly): inject ``{"dataType": data_type}`` into the
request body that ``submit_job`` sends. Passing nothing / ``None`` is behaviorally identical
to stock cqlib.
"""
from __future__ import annotations

import ast
from typing import Any

import numpy as np

_PENDING_ATTR = "_iq_pending_data_type"
_PATCHED_FLAG = "_iq_patch_applied"


def enable_iq() -> None:
    """Idempotently patch ``BasePlatform`` to honor a ``data_type`` kwarg on submit_job."""
    from cqlib.quantum_platform.base import BasePlatform

    if getattr(BasePlatform, _PATCHED_FLAG, False):
        return

    orig_submit_job = BasePlatform.submit_job
    orig_handler = BasePlatform.handler_run_experiment_result

    def submit_job(self, *args, data_type: str | None = None, **kwargs):
        # Stash on the instance; the handler wrapper reads it when building the request.
        setattr(self, _PENDING_ATTR, data_type)
        try:
            return orig_submit_job(self, *args, **kwargs)
        finally:
            setattr(self, _PENDING_ATTR, None)

    def handler_run_experiment_result(self, data):
        data_type = getattr(self, _PENDING_ATTR, None)
        if data_type is not None and isinstance(data, dict):
            data = {**data, "dataType": data_type}
        return orig_handler(self, data)

    BasePlatform.submit_job = submit_job
    BasePlatform.handler_run_experiment_result = handler_run_experiment_result
    setattr(BasePlatform, _PATCHED_FLAG, True)


def parse_event_iq(event_iq: Any) -> tuple[np.ndarray, np.ndarray]:
    """Parse one ``Event_IQ`` field into ``(I, Q)`` float arrays.

    The platform returns ``Event_IQ`` as a *string* of a 2D list
    ``"[[I0, I1, ...], [Q0, Q1, ...]]"`` (one entry per shot). Accepts the raw string or an
    already-parsed list.
    """
    if isinstance(event_iq, str):
        event_iq = ast.literal_eval(event_iq)
    arr = np.asarray(event_iq, dtype=float)
    if arr.ndim != 2 or arr.shape[0] != 2:
        raise ValueError(f"unexpected Event_IQ shape {arr.shape}; expected (2, n_shots)")
    return arr[0], arr[1]


def iq_centroid(event_iq: Any) -> complex:
    """Mean IQ point (I_mean + 1j*Q_mean) of a prepared state's shots — its 'center'."""
    i, q = parse_event_iq(event_iq)
    return complex(i.mean(), q.mean())


def classify_shots(event_iq: Any, center0: complex, center1: complex) -> np.ndarray:
    """Nearest-center classification of each shot → array of 0/1.

    ``center0``/``center1`` are the |0>/|1> reference centroids. Per the official note, the
    readout sphere centers drift (the cloud re-runs readout calibration every ~30 min), so
    re-measure |0> and |1> per day / per need with ``iq_centroid`` and feed fresh centers
    here — do NOT reuse stale centers.
    """
    i, q = parse_event_iq(event_iq)
    pts = i + 1j * q
    d0 = np.abs(pts - center0)
    d1 = np.abs(pts - center1)
    return (d1 < d0).astype(int)


def p1_from_iq(event_iq: Any, center0: complex, center1: complex) -> float:
    """Population of |1> from nearest-center classification."""
    labels = classify_shots(event_iq, center0, center1)
    return float(labels.mean())
