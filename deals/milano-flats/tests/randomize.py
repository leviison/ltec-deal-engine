"""Randomized set-ups for Milano Flats, used by tests/test_parity.py (Python vs JS) and the reconciliation check.
Milano adds interest-only-then-amortizing debt and an asset management fee on equity (schema 12, #48); The Bend's
randomizer covers every other input, so this one runs it on Milano and then varies the debt and fee."""
import importlib.util
import random
from pathlib import Path

_f = Path(__file__).resolve().parents[2] / "the-bend" / "tests" / "randomize.py"
_spec = importlib.util.spec_from_file_location("randomize_the_bend_for_milano", _f)
_bend = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_bend)


def randomized(base, seed):
    inp = _bend.randomized(base, seed)
    r = random.Random(5000 + seed)
    d = inp["deal"]
    d["debt_service_method"] = r.choice(["io_then_amortizing", "io_then_amortizing", "interest_only", "fixed"])
    d["loan_io_years"] = r.choice([0, 2, 2, 3, 5, 7])
    d["loan_amort_years"] = r.choice([25, 30, 30, 35])
    d["loan_rate"] = r.uniform(0.0, 0.08) if r.random() < 0.1 else r.uniform(0.05, 0.075)
    d["asset_mgmt_fee_pct_of_equity"] = r.choice([0.0, 0.01, 0.01, 0.02])
    for k in ("sponsor", "custom"):
        c = inp["cases"][k]
        c["sale_price"] = r.uniform(1.4e7, 2.4e7)
    return inp
