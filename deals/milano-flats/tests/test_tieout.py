"""Milano Flats acceptance tests: at default inputs the engine reproduces the Redstone investor deck (Dec 2026).

The deck prints whole dollars, so lines tie within $1-2 (rounding of its printed inputs).
- operations by year (p16): income, expenses, NOI
- debt (p15, p17): $9,089,500, 2 years interest-only, then 30-year amortization; DSCR
- asset management fee (p17): 1% of invested equity, $59,024 a year
- cash flow to the partnership and net sale proceeds (p17)
- the waterfall (p17-18): LP 16.3% IRR / 1.98x, $5.80M profit, GP promote $1.50M
- the deck's $250K example (p18)
Run: python -m pytest  (or python deals/milano-flats/tests/test_tieout.py)
"""
import sys
from pathlib import Path

DEAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEAL.parents[1]))
from engine.core import apply_variant, load_deal, run_all, run_case  # noqa: E402

INP = load_deal(DEAL / "deal.json")
RES = run_all(INP)
SP = RES["cases"]["sponsor"]

DECK = {  # deck p16-18
    "total_income": [1653102, 1775909, 1827206, 1918236, 1975783],
    "opex": [604774, 620644, 637661, 657877, 677614],
    "noi": [1048328, 1155265, 1189545, 1260359, 1298170],
    "capex": [24000] * 5,
    "debt_service": [576820, 576820, 678412, 678412, 678412],
    "dscr": [1.82, 2.00, 1.75, 1.86, 1.91],
    "asset_mgmt_fee": [59024] * 5,
    "cash_to_partnership": [388484, 495421, 428109, 498923, 11395863],
    "net_sale_proceeds": 10859129,
    "acquisition_cost": 14991890,
    "lp": [388484, 495421, 428109, 498923, 9894214],
    "lp_profit": 5802761,
    "gp_promote": 1.50e6,
    "example_250k": [16455, 20984, 18133, 21132, 419077],
}


def close(a, b, tol):
    assert a is not None and b is not None, (a, b)
    assert abs(a - b) <= tol, f"{a} vs {b} (tol {tol})"


def series(mine, theirs, tol=2.0):
    assert len(mine) == len(theirs), (mine, theirs)
    for a, b in zip(mine, theirs):
        close(a, b, tol)


def test_operations_tie_to_deck():
    o = SP["operations"]
    for k in ("total_income", "opex", "noi", "capex"):
        series(o[k], DECK[k])


def test_debt_ties_to_deck():
    o = SP["operations"]
    series(o["debt_service"], DECK["debt_service"], 1.0)
    for noi, ds, d in zip(o["noi"], o["debt_service"], DECK["dscr"]):
        close(noi / ds, d, 0.005)
    # two years interest-only: no principal paid; then 36 monthly payments
    assert o["loan_balance_end"][1] == INP["deal"]["loan_amount"]
    close(o["loan_balance_end"][4], 8754749.38, 0.01)


def test_fees_and_cash_tie_to_deck():
    o = SP["operations"]
    series(o["asset_mgmt_fee"], DECK["asset_mgmt_fee"], 0.5)
    cash = list(o["operating_cash_flow"])
    cash[-1] += SP["exit"]["net_sale_proceeds"]
    series(cash, DECK["cash_to_partnership"])
    close(SP["exit"]["net_sale_proceeds"], DECK["net_sale_proceeds"], 0.5)
    close(INP["deal"]["lp_equity"] + INP["deal"]["loan_amount"], DECK["acquisition_cost"], 0.5)


def test_waterfall_ties_to_deck():
    series(SP["waterfall"]["lp"], DECK["lp"])
    close(round(SP["lp"]["irr"], 3), 0.163, 1e-9)
    close(round(SP["lp"]["multiple"], 2), 1.98, 1e-9)
    close(sum(SP["waterfall"]["lp"]) - INP["deal"]["lp_equity"], DECK["lp_profit"], 3)
    close(SP["gp_promote_total"], DECK["gp_promote"], 5000)
    # yearly cash yields (p18; Year 5 without the sale) and the 7.7% average, which is Years 1-4
    yields = [x / INP["deal"]["lp_equity"] for x in SP["waterfall"]["lp"][:4]]
    yields.append(SP["operations"]["operating_cash_flow"][4] / INP["deal"]["lp_equity"])
    series([round(y, 3) for y in yields], [0.066, 0.084, 0.073, 0.085, 0.091], 1e-9)
    close(round(SP["lp"]["avg_cash_yield_y1_4"], 3), 0.077, 1e-9)


def test_250k_example_ties_to_deck():
    assert INP["investor"]["check"] == 250000
    series(SP["investor"]["distributions"], DECK["example_250k"], 1.0)


def test_exit_cap_variants_run():
    for alt in INP["meta"]["alternatives"]:
        if "set" in alt:
            r = run_case("sponsor", apply_variant(INP, alt))
            assert r["lp"]["irr"] is not None


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
