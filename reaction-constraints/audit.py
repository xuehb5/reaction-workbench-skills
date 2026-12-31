"""Finite plan audit. CLI: python audit.py ledger.json > audit.json"""
import json
import sys
from decimal import Decimal as D, InvalidOperation
from itertools import product
from pathlib import Path
from frontier import options


def num(x):
    try:
        v = D(str(x))
    except InvalidOperation as err:
        raise ValueError("expected a decimal number") from err
    if not v.is_finite():
        raise ValueError("nonfinite value")
    return v


def counts(x, zero=False):
    v = num(x)
    if v != int(v) or v < (0 if zero else 1):
        raise ValueError("invalid count")
    return int(v)


def grid(axes):
    if not axes or any(not isinstance(v, list) or not v for v in axes.values()):
        raise ValueError("empty domain")
    for row in product(*axes.values()):
        yield dict(zip(axes, row))


def booking(n, capacity, minutes, setup, quantum, rate, fixed=0):
    """One serial booking, setup once, last batch also uses a full cycle."""
    n, k = counts(n), counts(capacity)
    t, s, q, r, f = map(num, (minutes, setup, quantum, rate, fixed))
    if min(t, q) <= 0 or min(s, r, f) < 0:
        raise ValueError("invalid time or cost")
    batches = (n+k-1)//k
    used = s + batches*t
    billed = (used/q).to_integral_value(rounding="ROUND_CEILING")*q
    return dict(batches=batches, occupied_min=used, billed_min=billed, fee=f+billed*r)


def interval(x):
    a, b = map(num, x) if isinstance(x, list) else (num(x), num(x))
    if a > b:
        raise ValueError("reversed interval")
    return a, b


def evaluate(plan, spec):
    missing, fail, edge, margins, values = [], [], [], {}, {}
    for key, domain in spec.get("domain", {}).items():
        if not isinstance(domain, list) or not domain:
            raise ValueError("invalid domain: "+key)
        v = plan.get("set", {}).get(key)
        if v is None:
            missing.append("set."+key)
        elif v not in domain or isinstance(v, bool):
            fail.append("set."+key)
    for k, rule in spec["checks"].items():
        if not rule.get("source") or not rule.get("unit"):
            raise ValueError("constraint needs source and unit: "+k)
        x = plan.get("values", {}).get(k)
        if x is None:
            missing.append(k)
            continue
        a, b = interval(x)
        values[k] = (a,b)
        spans = []
        if "min" in rule:
            spans.append((a-num(rule["min"]), b-num(rule["min"])))
        if "max" in rule:
            spans.append((num(rule["max"])-b, num(rule["max"])-a))
        margins[k] = min(lo for lo, hi in spans)
        if any(hi < 0 for lo, hi in spans):
            fail.append(k)
        elif margins[k] < 0:
            edge.append(k)
    missing.extend(plan.get("unknown", []))
    fail.extend(plan.get("violations", []))
    status = "reject" if fail else "incomplete" if missing else "uncertain" if edge else "pass"
    return dict(id=plan["id"], status=status, failed=fail, unknown=missing,
                straddles=edge, worst_margin=margins, source=plan["source"],
                set=plan.get("set", {}), values=values)


def audit(spec):
    goals = spec["goals"]
    if not spec["plans"] or not spec["checks"] or not goals or any(
            k not in spec["checks"] or v not in ("min","max") for k,v in goals.items()):
        raise ValueError("need plans, checks and explicit objectives")
    for k, rule in spec["checks"].items():
        if not ({"min","max"} & rule.keys()):
            raise ValueError("missing limit: "+k)
        if "min" in rule and "max" in rule and num(rule["min"])>num(rule["max"]):
            raise ValueError("inconsistent limits: "+k)
    rows = [evaluate(p,spec) for p in spec["plans"]]
    if len({r["id"] for r in rows}) != len(rows) or any(
            not r["id"] or not r["source"] for r in rows):
        raise ValueError("need distinct versioned ids and sources")
    def vector(r):
        return tuple(r["values"][k][1] if d=="min" else -r["values"][k][0]
                     for k,d in goals.items())
    def dominates(a,b):
        return a != b and all(i<=j for i,j in zip(a,b))
    front = []
    for r in rows:
        if r["status"] != "pass":
            continue
        x = vector(r)
        if not any(dominates(y,x) for _,y in front):
            front = [(i,y) for i,y in front if not dominates(x,y)]
            front.append((r["id"],x))
    return {"pareto":[i for i,_ in front], "rows":rows, "checks":spec["checks"],
            "goals":goals, "domain":spec.get("domain", {})}


def dose(data):
    """Validated wrapper around the original workbench sample frontier."""
    pts = []
    for p in data["observations"]:
        v = {k:float(num(p[k])) for k in ("eq","minutes","x","lo","hi")}
        if not (1<=v["eq"]<=1000 and 0<=v["minutes"]<float("inf")
                and 0<=v["lo"]<=v["x"]<=v["hi"]<=1):
            raise ValueError("invalid observation")
        pts.append(v)
    if len({(p["eq"],p["minutes"]) for p in pts}) != len(pts) or not pts:
        raise ValueError("need distinct aggregated observations")
    cutoff, cap, target = [float(num(data[k])) for k in ("cutoff","cap","target")]
    if not (0<target<=1 and 0<cutoff<float("inf")):
        raise ValueError("invalid threshold")
    return options(pts,cutoff,cap,target)


if __name__ == "__main__":
    try:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"), parse_float=D)
        out = audit(data)
        if "dose" in data:
            out["dose"] = dose(data["dose"])
        print(json.dumps(out, default=str, ensure_ascii=False, indent=2, allow_nan=False))
    except (KeyError, ValueError, TypeError, IndexError, InvalidOperation, OSError) as exc:
        sys.exit("Invalid ledger: "+str(exc))
