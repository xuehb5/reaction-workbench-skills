"""Independent audits of ordered traces, held-out predictions and interval decisions."""
from collections import Counter, defaultdict
from math import isfinite, fsum
from statistics import mean
import json, sys
from pathlib import Path


def finite(x):
    if isinstance(x,bool) or not isfinite(float(x)):
        raise ValueError('non-finite value')
    return float(x)


def regress(points):
    if len(points)<2: raise ValueError('insufficient points')
    x,y=zip(*points)
    xm,ym=mean(x),mean(y)
    xx=fsum((u-xm)**2 for u in x)
    if not xx: raise ValueError('no x variation')
    k=fsum((u-xm)*(v-ym) for u,v in points)/xx
    b=ym-k*xm
    rss=fsum((v-k*u-b)**2 for u,v in points)
    tss=fsum((v-ym)**2 for v in y)
    return dict(n=len(x),slope=k,intercept=b,r2=1-rss/tss if tss else None)


def curve(c):
    r=c['rows']
    if len(r)<2 or len({p['row'] for p in r})!=len(r): raise ValueError('short or ambiguous trace')
    x=[finite(p['x']) for p in r]
    y=[finite(p['y']) for p in r]
    issues=[]
    descending=[r[i+1]['row'] for i,(a,b) in enumerate(zip(x,x[1:])) if b<a]
    if descending: issues.append('axis_reversal')
    peak=max(y)
    peaks=[i for i,z in enumerate(y) if z==peak]
    if 0 in peaks or len(r)-1 in peaks: issues.append('peak_at_boundary')
    if len(peaks)>1: issues.append('tied_peak')
    windows=[]
    for lo,hi in c.get('windows',[]):
        lo,hi=finite(lo),finite(hi)
        if lo>=hi: raise ValueError('invalid fit bounds')
        ids=[i for i,v in enumerate(x) if lo<=v<=hi]
        data=dict(bounds=[lo,hi],rows=[r[i]['row'] for i in ids])
        if not descending and len({x[i] for i in ids})>=2:
            data.update(regress([(x[i],y[i]) for i in ids]))
        else:
            data['status']='insufficient_or_nonmonotone'
        windows.append(data)
    return dict(id=c['id'],source=c['source'],n=len(r),x_unit=c['x_unit'],y_unit=c['y_unit'],
        first=r[0],last=r[-1],peak=peak,peak_rows=[r[i] for i in peaks],issues=issues,
        reversed_at=descending,windows=windows,
        signed_trapezoid=fsum((x[i+1]-x[i])*(y[i]+y[i+1])/2 for i in range(len(x)-1)))


def compare(splits):
    if not splits or len({p['id'] for p in splits})!=len(splits): raise ValueError('invalid or duplicate split')
    estimators=sorted(splits[0]['pred'])
    if len(estimators)!=2:raise ValueError('expected two methods')
    rows=[]
    counts=Counter()
    for s in splits:
        train,test=s['train'],s['test']
        if not train or not test or len(set(train+test))!=len(train)+len(test):raise ValueError('train/test overlap or duplicate ID')
        if sorted(s['pred'])!=estimators:raise ValueError('inconsistent methods')
        if set(test)!=set(s['truth']): raise ValueError('truth identity mismatch')
        counts.update(test)
        scores={}
        for name in estimators:
            v=s['pred'][name]
            if set(v)!=set(test): raise ValueError('prediction identity mismatch')
            errors=[i for i in test if s['truth'][i]!=v[i]]
            scores[name]=dict(accuracy=1-len(errors)/len(test),wrong=errors)
        a,b=estimators
        only_a=sorted(set(scores[b]['wrong'])-set(scores[a]['wrong']))
        only_b=sorted(set(scores[a]['wrong'])-set(scores[b]['wrong']))
        delta=(len(only_a)-len(only_b))/len(test)
        if abs(scores[a]['accuracy']-scores[b]['accuracy']-delta)>1e-10:raise ArithmeticError('paired check')
        rows.append(dict(id=s['id'],n_test=len(test),scores=scores,first_only=only_a,second_only=only_b,paired_delta=delta))
    diffs=[r['paired_delta'] for r in rows]
    return dict(order=estimators,folds=rows,macro_delta=mean(diffs),range_delta=[min(diffs),max(diffs)],
                repeated_test_ids={i:n for i,n in counts.items() if n>1},
                omit_one_split={r['id']:mean(diffs[:j]+diffs[j+1:]) for j,r in enumerate(rows)} if len(rows)>1 else {})


def classify(row):
    lo,hi,t=map(finite,[row['low'],row['high'],row['limit']])
    if lo>hi:raise ValueError('reversed interval')
    ops={'>=':lambda v:v>=t,'>':lambda v:v>t,'<':lambda v:v<t,'<=':lambda v:v<=t}
    z=[ops[row['op']](v) for v in (lo,hi)]
    return dict(**row,decision='pass' if all(z) else 'fail' if not any(z) else 'ambiguous')


def run(d):
    records=[]
    seen=set()
    for trace in d.get('curves',[]):
        if trace['id'] in seen:raise ValueError('duplicate trace identity')
        seen.add(trace['id'])
        try:records.append(curve(trace))
        except (ValueError,TypeError,KeyError) as e:
            records.append(dict(id=trace['id'],source=trace.get('source'),error=str(e)))
    if not (records or d.get('splits') or d.get('thresholds')):raise ValueError('empty input')
    return dict(traces=records,failed_traces=sum('error' in r for r in records),
                comparison=compare(d['splits']) if d.get('splits') else None,
                decisions=[classify(r) for r in d.get('thresholds',[])])


if __name__=='__main__':
    d=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    print(json.dumps(run(d),ensure_ascii=False,indent=2,allow_nan=False))
