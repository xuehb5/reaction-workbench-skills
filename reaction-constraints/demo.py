"""Synthetic interface example. No measured data or official cases."""
import json
from audit import booking, grid, num


def example():
    # Fixture R1: ten-unit stock, artificial instrument and response limits.
    domain = {"eq":[1, 1.5, 2], "minutes":[20, 40]}
    checks = {
        "B":{"max":10,"unit":"mmol","source":"R1 inventory"},
        "occupied":{"max":95,"unit":"min","source":"R1 booking"},
        "cost":{"max":120,"unit":"credits","source":"R1 budget"},
        "target":{"min":0.8,"unit":"fraction","source":"R1 product requirement"}
    }
    # Fixture R2: simulated intervals, target amount / initial limiting reagent.
    responses = [[0.5,0.6],[0.80,0.84],[0.78,0.88],[0.82,0.86],[0.81,0.85],[0.93,0.97]]
    probes, plans = [], []
    for i, (params, bounds) in enumerate(zip(grid(domain),responses),1):
        # Three reaction replicates + a blank with no B, capacity two.
        book = booking(4, 2, params["minutes"], 10, 30, 1)
        b = num(params["eq"])*3*2
        cost = book["fee"]+b*4
        plans.append(dict(id="P%d-v1"%i, source="demo.py R2 row %d"%i, set=params,
                          values=dict(B=b, occupied=book["occupied_min"], cost=cost, target=bounds)))
        probes.append(dict(**params, x=sum(bounds)/2, lo=bounds[0], hi=bounds[1]))
    return dict(domain=domain, checks=checks, goals={"cost":"min","occupied":"min","target":"max"},
                plans=plans, dose=dict(cutoff=40, cap=2, target=0.8, observations=probes))


if __name__ == "__main__":
    print(json.dumps(example(),default=str,indent=2))
