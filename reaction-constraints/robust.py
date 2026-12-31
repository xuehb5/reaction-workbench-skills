"""Scenario intersection and exact leave-one-condition breakpoints for finite plans."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal as D
from pathlib import Path
import json,sys
from audit import audit, num


def solve(data):
    scenarios=data['scenarios']
    if not scenarios: raise ValueError('no scenarios')
    summaries={k:audit(v) for k,v in scenarios.items()}
    first=next(iter(summaries.values()))
    goals=first['goals']
    units={k:v['unit'] for k,v in first['checks'].items()}
    priority=data.get('priority',[])
    if priority and (set(priority)!=set(goals) or len(priority)!=len(goals)):
        raise ValueError('priority must order all goals')
    by_id={}
    for label,s in summaries.items():
        if s['goals']!=goals or units!={k:v['unit'] for k,v in s['checks'].items()}:
            raise ValueError('incomparable objectives or units')
        for r in s['rows']:
            by_id.setdefault(r['id'],{})[label]=r
    audit_rows=[]
    for key,rows in by_id.items():
        firstrow=next(iter(rows.values()))
        if any(v['set']!=firstrow['set'] for v in rows.values()):
            raise ValueError('same ID used with different settings: '+key)
        reasons={}
        for k in scenarios:
            r=rows.get(k)
            if not r: reasons[k]='no scenario row'
            elif r['status']!='pass':
                reasons[k]={f:r[f] for f in ('status','failed','straddles','unknown','worst_margin')}
        bounds={}
        if not reasons:
            for k,d in goals.items():
                vals=[r['values'][k] for r in rows.values()]
                bounds[k]=max(v[1] for v in vals) if d=='min' else min(v[0] for v in vals)
        audit_rows.append(dict(id=key,settings=firstrow['set'],blockers=reasons,worst=bounds))
    robust=[p for p in audit_rows if not p['blockers']]
    def score(row,keys):
        return tuple(row['worst'][k]*(1 if goals[k]=='min' else -1) for k in keys)
    # A tied vector is kept; a strict improvement is required.
    def dominates(a,b):
        x,y=score(a,goals),score(b,goals)
        return x!=y and all(m<=n for m,n in zip(x,y))
    front=[]
    for r in robust:
        if not any(dominates(q,r) for q in front):
            front=[q for q in front if not dominates(r,q)]+[r]
    choice=None
    ties=[]
    delta={}
    if priority and front:
        best=min(score(r,priority) for r in front)
        ties=sorted(r['id'] for r in front if score(r,priority)==best)
        choice=ties[0]
        win=next(r for r in front if r['id']==choice)
        delta={r['id']:{k:r['worst'][k]-win['worst'][k] for k in goals} for r in front if r!=win}
    return dict(screening=audit_rows,guaranteed_front=[r['id'] for r in front],
                scenario_fronts={k:v['pareto'] for k,v in summaries.items()},
                priority=priority,selected=choice,equal_priority=ties,alternative_minus_selected=delta,
                units=units,conditions=summaries)


def thresholds(ledger, key):
    """Smallest inclusive single-resource cap allowing each eligible plan, other limits fixed."""
    if 'max' not in ledger['checks'][key]: raise ValueError('expected upper cap')
    base=deepcopy(ledger)
    rows=audit(base)['rows']
    events={}
    for r in rows:
        if r['unknown'] or set(r['failed']+r['straddles'])-{key} or key not in r['values']: continue
        hi=r['values'][key][1]
        if 'min' in base['checks'][key] and r['values'][key][0]<num(base['checks'][key]['min']): continue
        events.setdefault(hi,[]).append(r['id'])
    return [dict(cap=v,added=sorted(events[v])) for v in sorted(events)]


if __name__=='__main__':
    if sys.argv[1]=='--test':
        from demo import example
        s=example()
        up=deepcopy(s)
        up['checks']['B']['max']=12
        data=dict(scenarios=dict(nominal=up,tight=s),priority=['occupied','cost','target'])
        assert solve(data)['selected']=='P2-v1'
        assert solve(data)['scenario_fronts']['nominal']==['P5-v1']
        assert thresholds(up,'B')==[dict(cap=6,added=['P2-v1']),dict(cap=12,added=['P5-v1'])]
        s['plans'].pop(1)
        assert solve(data)['selected'] is None
        print('scenario, cap, missing-condition checks passed')
    else:
        obj=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'),parse_float=D)
        print(json.dumps(solve(obj),default=str,ensure_ascii=False,indent=2))
