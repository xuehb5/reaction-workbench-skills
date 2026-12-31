"""Compare defensible numerical interpretations on matched experimental units."""
import sys,json,math
from collections import defaultdict
from pathlib import Path
from statistics import median,mean

def valid(v):
    if v is None:return None
    if isinstance(v,bool) or not math.isfinite(float(v)):raise ValueError("nonfinite or Boolean")
    return float(v)

def summary(entries):
    if not entries:return dict(n=0)
    v=[r['delta'] for r in entries]
    by=defaultdict(list)
    for r in entries:by[r['block']].append(r)
    avg=mean(v)
    loo=[]
    for b,g in by.items():
        rest=[r['delta'] for r in entries if r['block']!=b]
        if not rest:continue
        other=mean(rest)
        loo.append(dict(omit=b,n=len(rest),mean=other,change=other-avg,reversal=avg*other<0))
    return dict(n=len(v),blocks=len(by),mean=avg,median=median(v),negative=sum(x<0 for x in v),
                positive=sum(x>0 for x in v),zero=v.count(0),min=min(v),max=max(v),
                block_equal_mean=mean(mean(r['delta'] for r in g) for g in by.values()),
                remove_block=sorted(loo,key=lambda e:-abs(e['change'])))

def compare(data):
    rows=data['rows']
    if not rows or len({r['id'] for r in rows})!=len(rows):raise ValueError("empty or duplicate ID")
    if not data['unit'] or not data['methods']['a'] or not data['methods']['b']:raise ValueError('unit and methods required')
    rules=data.get('rules',[])
    if len({r['name'] for r in rules})!=len(rules):raise ValueError("duplicate rule")
    paired,excluded=[],[]
    flips={r['name']:[] for r in rules}
    for r in rows:
        if not r['source'] or not r['id'] or r['block'] in (None,''):raise ValueError('missing identity or location')
        a,b=valid(r['a']),valid(r['b'])
        if a is None or b is None:
            excluded.append(r)
            continue
        row=dict(**r,delta=b-a)
        row['decisions']={}
        for rule in rules:
            bound=valid(rule['limit'])
            if not rule['source'] or bound is None:raise ValueError('unreferenced threshold')
            def passed(v):
                return {'>':v>bound,'>=':v>=bound,'<':v<bound,'<=':v<=bound}[rule['op']]
            decisions=[passed(a),passed(b)]
            row['decisions'][rule['name']]=decisions
            if decisions[0]!=decisions[1]:flips[rule['name']].append(r['id'])
        paired.append(row)
    return dict(unit=data['unit'],methods=data['methods'],rules=rules,n_input=len(rows),unpaired=excluded,
                changes=sorted(paired,key=lambda r:-abs(r['delta'])),crossing=flips,
                b_minus_a=summary(paired))

def demo():
    return dict(unit="index",methods=dict(a="simulated old window",b="simulated alternate window"),
                rules=[dict(name='strict',limit=5,op='>',source='simulated threshold')],
                rows=[dict(id=str(i),source='synthetic row '+str(i),block=g,a=a,b=b)
                      for i,(g,a,b) in enumerate([('L',5,6),('L',4,5),('L',5,6),('S',6,4),('T',2,None)])])

if __name__=='__main__':
    arg=sys.argv[1]
    x=demo() if arg=='--demo' else compare(json.loads(Path(arg).read_text(encoding='utf-8-sig')))
    print(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2))
