"""Run with python check.py. All fixtures are simulated."""
from copy import deepcopy
from demo import example
from audit import audit, booking, dose


def test():
    s = example()
    a = audit(s)
    assert a["pareto"] == ["P2-v1"]
    assert [r["status"] for r in a["rows"]] == [
        "reject","pass","uncertain","reject","reject","reject"]
    assert [r["failed"] for r in a["rows"]] == [
        ["target"],[],[],["cost"],["B"],["B","cost"]]
    assert [p["eq"] for p in dose(s["dose"])["pairs"]] == [1,2]
    assert dose(s["dose"])["uncertain"]
    assert booking(5,2,20,1,30,2,10) == dict(
        batches=3, occupied_min=61, billed_min=90, fee=190)
    s["checks"]["B"]["max"] = 12
    assert audit(s)["pareto"] == ["P5-v1"]
    s["plans"][4]["unknown"] = ["booking pending"]
    assert audit(s)["pareto"] == ["P2-v1"]
    del s["plans"][1]["values"]["B"]
    assert audit(s)["pareto"] == []
    s = example()
    s["plans"][1]["set"]["eq"] = 1.2
    assert audit(s)["rows"][1]["failed"] == ["set.eq"]
    for x in ([1,0],"NaN", "inf"):
        bad = deepcopy(s)
        bad["plans"][1]["values"]["target"] = x
        try:
            audit(bad)
        except ValueError:
            continue
        raise AssertionError(x)
    print("OK: simulated controls, interval bounds, booking, inventory, missing data and invalid inputs")


if __name__ == "__main__":
    test()
