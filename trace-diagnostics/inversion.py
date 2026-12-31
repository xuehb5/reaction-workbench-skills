from itertools import combinations
def _order(groups):
    """Maximum separated inversion. Input groups are sorted by the tested coordinate."""
    count=0
    best=None
    for group in groups:
        for v,w in combinations(group,2):
            gap=v["lo"]-w["hi"]
            if gap<=1e-12:continue
            count+=1
            if best is None or gap>best["gap"]:
                best=dict(first=v,second=w,gap=gap,extra_halfwidth=gap/2)
    return dict(violations=count,worst=best)


