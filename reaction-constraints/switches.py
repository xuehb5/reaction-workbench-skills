"""Exact inclusive budget/response switchpoints for bounded candidate plans."""
from decimal import Decimal
from itertools import groupby
import json,sys
from pathlib import Path

def number(x):
    v=Decimal(str(x))
    if not v.is_finite():raise ValueError("finite decimal required")
    return v

def bounds(x):
    l,h=map(number,x if isinstance(x,list) else [x,x])
    if l>h:raise ValueError("interval order")
    return l,h

def path(rows,priority,cap,goal):
    """Rows must be screened on all fixed requirements EXCEPT the two swept limits."""
    if not priority or any(direction not in ('min','max') for _,direction in priority):
        raise ValueError("explicit objective order required")
    cap,goal=map(number,[cap,goal])
    if cap<0 or not rows:raise ValueError('check cap and domain')
    seen=set()
    eligible=[]
    rejected=[]
    for r in rows:
        i=r['id']
        if not i or i in seen or not r['source']:raise ValueError("ID or provenance")
        seen.add(i)
        if r['fixed']!='pass':
            rejected.append(dict(id=i,reason=r['fixed']))
            continue
        if any(r.get(k) is None for k in ['cost','response']+[k for k,d in priority]):
            rejected.append(dict(id=i,reason='missing value'))
            continue
        low,price=bounds(r['cost'])
        if low<0:raise ValueError('negative cost')
        value=bounds(r['response'])[0]
        key=tuple(bounds(r[k])[1] if d=='min' else -bounds(r[k])[0] for k,d in priority)
        eligible.append((price,value,key,i))
    def sweep(cost):
        # Start with tight constraint. Admit all tied boundary events together.
        pool=[p for p in eligible if (p[1]>=goal if cost else p[0]<=cap)]
        get=lambda p:p[0] if cost else -p[1]
        best=None
        chosen=[]
        events=[]
        for z,group in groupby(sorted(pool,key=get),key=get):
            before=sorted(chosen)
            for price,value,key,i in group:
                if best is None or key<best:
                    best=key
                    chosen=[i]
                elif key==best:chosen.append(i)
            if before!=sorted(chosen):events.append(dict(boundary=z if cost else -z,winner=sorted(chosen)))
        return events
    feasible=[p for p in eligible if p[0]<=cap and p[1]>=goal]
    best=min([p[2] for p in feasible],default=None)
    def current(p):
        price,value,key,i=p
        return dict(id=i,cost_ceiling=price,response_floor=value,cap_slack=cap-price,goal_slack=value-goal,
                    eligible=price<=cap and value>=goal)
    return dict(selected=sorted(p[3] for p in feasible if p[2]==best),excluded_fixed_or_incomplete=rejected,
                audit=[current(p) for p in eligible],budget_ascending=sweep(True),target_descending=sweep(False))

def example():
    def p(i,c,y,t,state='pass'):
        return dict(id=i,cost=c,response=y,time=t,source='simulated trial',fixed=state)
    return dict(rows=[p('A',50,[68,72],30),p('B',[55,60],[71,74],24),
                      p('C',75,[73,75],18),p('D',45,75,5,'unconfirmed')],
                priority=[['time','min'],['cost','min']],cap=65,goal=70)

if __name__=='__main__':
    arg=sys.argv[1]
    result=example() if arg=='--demo' else path(**json.loads(Path(arg).read_text(encoding='utf-8-sig'),parse_float=Decimal))
    print(json.dumps(result,ensure_ascii=False,default=str,indent=2))
