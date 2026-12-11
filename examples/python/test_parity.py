"""Old against new (a differential test, also called a parity test).

The old module is the answer key. Each generated input goes to both modules.
A difference is a bug, unless a person approved it in the ledger below.

Run from this folder:
    uv run --with pytest --with hypothesis pytest -q -s test_parity.py
"""
from collections import Counter

import pytest
from hypothesis import given, settings, strategies as st

import legacy_pricing as old
import pricing as new

# ---------------------------------------------------------------- noise ----
# Differences that a person declared meaningless (timestamps, random ids,
# the order of unsorted lists). Remove them here, and only here, so a
# reviewer can audit the list. This module has no noise.
def normalise(outcome):
    return outcome


# --------------------------------------------------------------- ledger ----
# Approved differences. Each entry needs a reason a reviewer can check.
# A mismatch with no entry is a bug. At the end of the migration this list
# is the list of breaking changes.
APPROVED = [
    # {"fn": "parse_amount", "args": ("1.999",), "old": ("value", 199),
    #  "new": ("value", 200), "reason": "PAY-123: round, do not cut off"},
]


def is_approved(name, args, old_outcome, new_outcome):
    return any(
        entry["fn"] == name and entry["args"] == args
        and entry["old"] == old_outcome and entry["new"] == new_outcome
        for entry in APPROVED
    )


# ---------------------------------------------------------------- reach ----
# Counts how many inputs reached the real logic (a value came back) and how
# many only reached the error path (both sides raised). Two modules that
# both raise ValueError "match", and that match proves almost nothing.
REACH = Counter()


def outcome(fn, args):
    try:
        return ("value", fn(*args))
    except Exception as error:  # the error type is part of the behaviour
        return ("error", type(error).__name__)


def check(name, old_fn, new_fn, args):
    old_outcome = normalise(outcome(old_fn, args))
    new_outcome = normalise(outcome(new_fn, args))
    REACH[(name, old_outcome[0])] += 1
    if old_outcome != new_outcome and not is_approved(name, args, old_outcome, new_outcome):
        raise AssertionError(f"{name}{args!r}: old={old_outcome} new={new_outcome}")


def parity(name, old_fn, new_fn, *strategies, examples=2000):
    # derandomize=True: the same inputs on each run, so a red run stays red.
    @settings(max_examples=examples, deadline=None, derandomize=True)
    @given(st.tuples(*strategies))
    def run(args):
        check(name, old_fn, new_fn, args)

    run()


# --------------------------------------------------------------- inputs ----
# Built from the shape of real inputs (the grammar), plus near-misses.
# Random text alone hit the error path 88% of the time in a measured run.
digits = st.text("0123456789", min_size=1, max_size=7)
padding = st.sampled_from(["", " ", "  ", "\t"])


def build_amount(left, sign, pound, whole, fraction, right):
    return f"{left}{sign}{pound}{whole}{fraction}{right}"


valid_amount = st.builds(
    build_amount,
    padding,
    st.sampled_from(["", "-"]),
    st.sampled_from(["", "£"]),
    st.one_of(digits, st.just(""), st.just("1,234"), st.just("12,345,678")),
    st.one_of(st.just(""), st.just("."), digits.map(lambda d: "." + d[:4])),
    padding,
)
near_miss = st.text("0123456789.,-£ +_%OFx", max_size=10)
amounts = st.one_of(valid_amount, valid_amount, valid_amount, near_miss, st.none())

valid_code = st.one_of(
    st.integers(0, 200).map(lambda n: f"{n}%"),
    st.integers(0, 500).map(lambda n: f"OFF{n}"),
    st.integers(0, 500).map(lambda n: f" off{n} "),
    st.sampled_from(["", "SAVE", "FREESHIP"]),
)
codes = st.one_of(valid_code, valid_code, valid_code, near_miss, st.none())
pence = st.integers(-10_000_000, 10_000_000)


# ---------------------------------------------------------------- tests ----
def test_parse_amount_matches_the_old_module():
    parity("parse_amount", old.parse_amount, new.parse_amount, amounts)


def test_apply_discount_matches_the_old_module():
    parity("apply_discount", old.apply_discount, new.apply_discount, pence, codes)


def test_total_matches_the_old_module():
    parity("total", old.total, new.total, st.lists(amounts, max_size=5), codes)


def test_the_check_can_fail():
    """Plant one small bug. The check must go red, or the check is worthless."""

    def planted_bug(amount, code):
        # Bug: forgets the 100% cap, so "150%" takes off more than the price.
        text = (code or "").upper().strip()
        if text.endswith("%"):
            return amount - (amount * int(text[:-1])) // 100
        return new.apply_discount(amount, code)

    with pytest.raises(AssertionError):
        parity("planted", old.apply_discount, planted_bug, pence, codes)


def test_inputs_reach_the_real_logic():
    """Runs last. Prints the split, and fails if most inputs only raise."""
    print()
    for name in ("parse_amount", "apply_discount", "total"):
        values, errors = REACH[(name, "value")], REACH[(name, "error")]
        share = values / (values + errors)
        print(f"reach {name}: {values} returned a value, {errors} raised ({share:.0%} real logic)")
        assert share >= 0.5, f"{name}: most inputs only reach the error path"
