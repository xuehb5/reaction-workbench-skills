"""Exact estimability check for rational, fixed-effect experimental designs."""
import json,sys
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path


def reduce_rows(rows):
    a=[[F(str(v)) for v in r] for r in rows]
    if not a or len({len(r) for r in a})!=1: raise ValueError('nonempty rectangular matrix required')
    piv=[]
    for j in range(len(a[0])):
        k=len(piv)
        i=next((i for i in range(k,len(a)) if a[i][j]),None)
        if i is None: continue
        a[k],a[i]=a[i],a[k]
        a[k]=[v/a[k][j] for v in a[k]]
        for i in range(len(a)):
            if i==k: continue
            scale=a[i][j]
            a[i]=[v-scale*w for v,w in zip(a[i],a[k])]
        piv.append(j)
    return a,piv


def inspect(data):
    features=data['features']
    rows=data['observations']
    if not rows or not features or not data['contrasts'] or len(set(features))!=len(features):
        raise ValueError('need observations, unique features and contrasts')
    if len(set(r['unit'] for r in rows))!=len(rows): raise ValueError('repeated unit, aggregate or model dependence first')
    x=[r['x'] for r in rows]
    if any(len(v)!=len(features) for v in x+list(data['contrasts'].values())): raise ValueError('wrong feature count')
    a,piv=reduce_rows(x)
    null=[]
    for j,name in enumerate(features):
        if j in piv: continue
        v=[F(0)]*len(features)
        v[j]=F(1)
        for i,p in enumerate(piv): v[p]=-a[i][j]
        null.append(v)
    aliases=[{f:str(q) for f,q in zip(features,v) if q} for v in null]
    verdict={}
    for k,c in data['contrasts'].items():
        bad=[i for i,v in enumerate(null) if sum(z*F(str(w)) for z,w in zip(v,c))!=0]
        verdict[k]=dict(estimable=not bad,confounded_by=bad)
    df=len(x)-len(piv)
    return dict(rank=len(piv),residual_df=df,null_directions=aliases,contrasts=verdict,
                all_estimable=all(v['estimable'] for v in verdict.values()),error_df_available=df>0)


def repair(d):
    candidates=d.get('options',[])
    if len(candidates)>12: raise ValueError('preselect at most 12 optional additions')
    for n in range(len(candidates)+1):
        found=[]
        for extra in combinations(candidates,n):
            info=inspect(dict(d,observations=d['observations']+list(extra)))
            if info['all_estimable'] and info['residual_df']>=d.get('min_df',0):
                found.append(dict(units=[r['unit'] for r in extra],audit=info))
        if found:return found
    return []


def example():
    return dict(features=['intercept','treatment','batch2'],
        observations=[dict(unit=k,x=v) for k,v in zip('abcd',[[1,0,0],[1,0,0],[1,1,1],[1,1,1]])],
        contrasts=dict(effect=[0,1,0],joint=[0,1,1]),min_df=1,
        options=[dict(unit='e',x=[1,0,1]),dict(unit='f',x=[1,1,0]),dict(unit='g',x=[1,0,0])])


if __name__=='__main__':
    if sys.argv[1]=='--demo':
        d=example()
        result=inspect(d)
        assert result['rank']==2 and not result['contrasts']['effect']['estimable']
        assert result['contrasts']['joint']['estimable']
        assert [e['units'] for e in repair(d)]==[['e'],['f']]
        print(json.dumps(d,indent=2))
    else:
        d=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
        print(json.dumps(dict(original=inspect(d),minimal_additions=repair(d)),ensure_ascii=False,indent=2))
