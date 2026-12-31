"""Finite-domain decision certificates. Python 3.10+, no dependencies.
Use the task's own formulas in the caller. An id is one complete plan.
"""
import itertools, json, sys
from decimal import Decimal as D
from pathlib import Path

def dec(v):
    d=D(str(v))
    if not d.is_finite():raise ValueError("nonfinite number")
    return d

def test(rule, val):
    if val is None:return "unknown",None
    op=rule["op"]
    bound=rule["bound"]
    if op=="in":return ("pass" if val in bound else "fail"),None
    if op=="is":
        if type(bound)!=type(val):raise ValueError('check category or Boolean type')
        return ("pass" if val==bound else "fail"),None
    a,b=map(dec,val if isinstance(val,list) else [val,val])
    if b<a:raise ValueError("reversed interval")
    if op=="==":
        lo,hi=dec(bound)-b,dec(bound)-a
        return ("pass" if lo==hi==0 else "unknown" if lo<=0<=hi else "fail"),[lo,hi]
    if op not in ("<=","<",">=",">"):raise ValueError(op)
    lo,hi=(dec(bound)-b,dec(bound)-a) if op[0]=="<" else (a-dec(bound),b-dec(bound))
    bad=lambda v:v<0 if "=" in op else v<=0
    return ("fail" if bad(hi) else "unknown" if bad(lo) else "pass"),[lo,hi]

def evaluate(spec,row):
    evidence={}
    for k,rule in spec.items():
        if not rule["source"] or not rule["unit"]:raise ValueError(k)
        val=row['computed'].get(k)
        state,margin=test(rule,val)
        evidence[k]=dict(value=val,margin=margin,state=state)
    fails=[k for k,v in evidence.items() if v["state"]=="fail"]
    gaps=[k for k,v in evidence.items() if v["state"]=="unknown"]
    return dict(id=row['id'],state="fail" if fails else "hold" if gaps else "pass",
                failed=fails,unknown=gaps,evidence=evidence)

def solve(spec,rows,axes,priority=()):
    if not rows or not spec or not axes or len(set(axes))!=len(axes):raise ValueError("need rules, rows and setting keys")
    index={}
    results=[]
    candidates=[]
    parents=[]
    for row in rows:
        i=row['id']
        if not row.get("source") or not i or i in index:raise ValueError("need source and unique id")
        index[i]=row
        r=evaluate(spec,row)
        results.append(r)
        if row['kind']=="original":parents.append(row)
        elif row['kind']=="candidate":candidates.append(r)
        else:raise ValueError("kind")
    if not candidates:raise ValueError('enumerate candidate domain first')
    valid=[index[r['id']] for r in candidates if r["state"]=="pass"]
    def rank(row):
        return tuple(dec(row['objectives'][key])*(1 if mode=='min' else -1) for key,mode in priority)
    if any(d not in ('min','max') for _,d in priority):raise ValueError("sense")
    def best(xs,f):
        if not xs:return []
        v=min(map(f,xs))
        return [x['id'] for x in xs if f(x)==v]
    def changes(a,b):
        return {k:[a['settings'][k],b['settings'][k]] for k in axes if a['settings'][k]!=b['settings'][k]}
    repairs={}
    for old in parents:
        permitted=[v for v in valid if set(changes(old,v))<=set(old['editable'])]
        ids=best(permitted,lambda v:(len(changes(old,v)),rank(v)))
        repairs[old['id']]=[dict(id=i,changes=changes(old,index[i])) for i in ids]
    # If no fully feasible candidate, distinguish proven conflict from missing proof.
    core=[]
    if all(r['failed'] for r in candidates):
        core=list(spec)
        for key in list(core):
            rest=set(core)-{key}
            if all(rest.intersection(r['failed']) for r in candidates):core.remove(key)
    witnesses={k:next(r['id'] for r in candidates if set(core).intersection(r['failed'])=={k}) for k in core}
    counts={k:sum(k in r['failed'] for r in candidates) for k in spec}
    alone={k:[r['id'] for r in candidates if r['failed']==[k] and not r['unknown']] for k in spec}
    return dict(trials=len(candidates),passed=len(valid),failed=sum(bool(r['failed']) for r in candidates),
                held=sum(r["state"]=="hold" for r in candidates),ranking=priority,rules=spec,rows=results,
                winner=best(valid,rank),nearest_allowed=repairs,fail_counts=counts,only_blocker=alone,
                irreducible_conflict=core,necessity_witness=witnesses)

def demo():
    rules={k:dict(op=op,bound=b,unit=u,source='simulated terms §'+str(j+1))
        for j,(k,op,b,u) in enumerate([('cost','<=',80,'credits'),('time','<=',60,'min'),('valid','>=',2,'samples'),('ready','is',True,'bool')])}
    rows=[]
    for n,d in itertools.product([1,2,3],[10,20,30]):
        rows.append(dict(id=f'{n}x{d}',source='simulated finite grid',kind='candidate',settings=dict(n=n,d=d),
                         computed=dict(cost=20+20*n+d,time=10+n*d,valid=n,ready=True),objectives=dict(duration=d)))
    for i in [0,5,8]:
        rows.append(dict(rows[i],id='original-'+str(i),kind='original',editable=['n','d']))
    return dict(spec=rules,rows=rows,axes=['n','d'],priority=[['duration','max']])

if __name__=='__main__':
    arg=sys.argv[1]
    obj=demo() if arg=='--demo' else solve(**json.loads(Path(arg).read_text(encoding='utf-8-sig'),parse_float=D))
    print(json.dumps(obj,ensure_ascii=False,indent=2,default=str))
