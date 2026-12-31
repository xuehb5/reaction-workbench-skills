"""Reaction Advisor | radvisor/dose_frontier.py | point_label and options."""
def point_label(v):
    return f"{v['eq']:g} eq、{v['minutes']:g} 分钟"


def options(obs,cutoff,cap,target):
    """Earliest lower-bound success per dose. A later or larger pair may be dominated."""
    if cap is not None and not 1<=cap<=1000:
        raise ValueError("B 当量上限应在 1–1000 之间")
    eligible=sorted((v for v in obs if v["minutes"]<=cutoff and (cap is None or v["eq"]<=cap)),
                    key=lambda v:(v["eq"],v["minutes"]))
    boundary=[]
    possible=[]
    for v in eligible:
        if v["hi"]<target:continue
        if v["lo"]<target:
            possible.append(v)
            continue
        if boundary and v["minutes"]>=boundary[-1]["minutes"]:continue
        boundary.append({k:v[k] for k in ("eq","minutes","lo","hi","x")})
    uncertain=any(not any(z["eq"]<=v["eq"] and z["minutes"]<=v["minutes"] for z in boundary)
                  for v in possible)
    head=f"截至 {cutoff:g} 分钟"+(f"，B 不超过 {cap:g} eq" if cap is not None else "")
    if not eligible:head+="，没有符合限制的取样点。"
    elif not boundary:head+="，没有观测下界达标的组合。"
    elif len(boundary)==1:head+="，兼顾较少 B 和较短时间的达标点为 "+point_label(boundary[0])+"。"
    else:
        low,fast=boundary[0],boundary[-1]
        head+=f"，省 B 选 {point_label(low)}。省时间选 {point_label(fast)}。"
    if uncertain:head+="另有区间跨过目标，更省或更快的选择尚不能排除。"
    return dict(cutoff=cutoff,cap=cap,pairs=boundary,uncertain=uncertain,observations=len(eligible),summary=head,
                scope="仅比较观测下界达标的取样点，允许在该点停反应。不能推断实际最短时间、最低用量或继续反应后的转化。")


