"""Enumerate small designs, with controls and validation explicitly reserved."""
from itertools import combinations
from booking import booking, num, counts, D
import json, sys, random


def design(d):
    arms=d['arms']
    ids=[a['id'] for a in arms]
    if not arms or len(set(ids))!=len(ids) or len(arms)>16:
        raise ValueError('require 1..16 distinct arms')
    if not set(d['mandatory'])<=set(ids): raise ValueError('unknown mandatory arm')
    m=num(d['limit']['cost'])
    if min(m,num(d['limit']['minutes']),num(d['limit']['stock']),num(d['fixed']))<0:
        raise ValueError('negative budget')
    rows=[]
    for k in range(1,len(ids)+1):
        for subset in combinations(arms,k):
            names=[a['id'] for a in subset]
            failures=[]
            missing=set(d['mandatory'])-set(names)
            if missing: failures.append(['mandatory',sorted(missing)])
            covered={b for a in subset for b in a['covers']}
            gaps=set(d['required'])-covered
            if gaps: failures.append(['uncovered',sorted(gaps)])
            for pair in d.get('exclude',[]):
                if set(pair)<=set(names): failures.append(['incompatible',pair])
            n=sum(counts(a['rep']) for a in subset)
            run=booking(n=n,**d['machine'])
            if any(num(a[f])<0 for a in subset for f in ('qty','fee')):
                raise ValueError('negative resources')
            values=dict(cost=run['fee']+num(d['fixed'])+sum(num(a['fee'])*counts(a['rep']) for a in subset),
                        minutes=run['occupied_min'],stock=sum(num(a['qty'])*counts(a['rep']) for a in subset))
            for name,v in values.items():
                if v>num(d['limit'][name]): failures.append([name,v-num(d['limit'][name])])
            rows.append(dict(arms=names,covered=sorted(covered),n=n,booking=run,**values,failed=failures))
    ok=[r for r in rows if not r['failed']]
    if not ok: return dict(status='no_design',evaluations=rows)
    best=min(ok,key=lambda r:(r['cost'],r['minutes'],r['stock'],r['arms']))
    rng=random.Random(d['seed'])
    order=[]
    for phase in ('screen','validation'):
        group=[a for a in arms if a['id'] in best['arms'] and a['phase']==phase]
        for j in range(max([counts(a['rep']) for a in group]+[0])):
            block=[a['id'] for a in group if counts(a['rep'])>j]
            rng.shuffle(block)
            order.extend(dict(phase=phase,arm=i,rep=j+1) for i in block)
    if len(order)!=best['n']: raise ValueError('unknown phase')
    return dict(status='candidate',best=best,seed=d['seed'],order=order,feasible=len(ok),evaluations=rows)


def example():
    def arm(i,cover,fee=1,phase='screen'):
        return dict(id=i,covers=cover,fee=fee,qty=1,rep=2,phase=phase)
    return dict(mandatory=['control','verify'],required=['low','high'],seed=41,fixed=3,
                machine=dict(capacity=2,minutes=10,setup=5,quantum=15,rate=1),
                limit=dict(cost=62,minutes=50,stock=8),arms=[
                arm('control',[]),arm('A',['low']),arm('B',['high'],2),
                arm('C',['high'],5),arm('verify',[],1,'validation')])


if __name__=='__main__':
    arg=sys.argv[1]
    x=example() if arg=='--demo' else design(json.loads(open(arg,encoding='utf-8-sig').read(),parse_float=D))
    print(json.dumps(x,ensure_ascii=False,default=str,indent=2))
