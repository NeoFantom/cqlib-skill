"""Offline tests for the IQ helpers (no network / no cqlib import needed).

Run:  python -m pytest .claude/skills/cqlib/helpers/test_iq_patch.py
or:   python .claude/skills/cqlib/helpers/test_iq_patch.py
"""
import numpy as np

from iq_patch import (
    parse_event_iq,
    iq_centroid,
    classify_shots,
    p1_from_iq,
)

# An Event_IQ field as returned by the platform: a *string* of [[I...], [Q...]].
SAMPLE = "[[10, 12, 100, 102], [10, 8, 100, 98]]"  # two shots near (10,9), two near (101,99)


def test_parse_event_iq_string_and_list():
    i, q = parse_event_iq(SAMPLE)
    assert i.tolist() == [10, 12, 100, 102]
    assert q.tolist() == [10, 8, 100, 98]
    # already-parsed list works too
    i2, q2 = parse_event_iq([[1, 2], [3, 4]])
    assert i2.tolist() == [1, 2] and q2.tolist() == [3, 4]


def test_parse_rejects_bad_shape():
    try:
        parse_event_iq([1, 2, 3])
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError on non-(2,n) input")


def test_centroid():
    c = iq_centroid(SAMPLE)
    assert np.isclose(c.real, 56.0) and np.isclose(c.imag, 54.0)


def test_classify_and_p1():
    center0 = complex(10, 9)
    center1 = complex(101, 99)
    labels = classify_shots(SAMPLE, center0, center1)
    assert labels.tolist() == [0, 0, 1, 1]
    assert np.isclose(p1_from_iq(SAMPLE, center0, center1), 0.5)


if __name__ == "__main__":
    test_parse_event_iq_string_and_list()
    test_parse_rejects_bad_shape()
    test_centroid()
    test_classify_and_p1()
    print("all iq_patch helper tests passed")
