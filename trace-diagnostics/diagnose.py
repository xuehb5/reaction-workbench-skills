"""Robust group screening and ordered interval checks. No automatic deletion."""
from collections import defaultdict
from math import isfinite
from statistics import mean, median
import json,sys
from inversion import _order


def analyze(rows, cutoff=3.5):
    if not rows or not isfinite(cutoff) or cutoff<=0: raise ValueError('bad input')
    groups=defaultdict(list)
    series=defaultdict(list)
    seen=set()
    missing=[]
    for r in rows:
        if not r.get('source') or not r.get('id') or r['id'] in seen:
            raise ValueError('need source and unique id')
        seen.add(r['id'])
        if r.get('value') is None:
            missing.append(r['id'])
            continue
        x=float(r['value'])
        if not isfinite(x): raise ValueError('nonfinite')
        a=dict(r,x=x)
        if r.get('group') is not None: groups[(r['metric'],r['unit'],r['group'])].append(a)
        if r.get('series') is not None:
            lo,hi,t=map(float,(r['lo'],r['hi'],r['position']))
            if not (all(map(isfinite,[lo,hi,t])) and lo<=x<=hi): raise ValueError('bounds')
            series[(r['metric'],r['unit'],r['series'])].append(dict(a,lo=lo,hi=hi,t=t))
    summary=[]
    for key, points in sorted(groups.items()):
        xx=[p['x'] for p in points]
        m=median(xx)
        mad=median(abs(x-m) for x in xx)
        flags=[]
        for i,p in enumerate(points):
            z=0.67448975*(p['x']-m)/mad if mad and len(xx)>=5 else None
            if z is not None and abs(z)>cutoff or mad==0 and p['x']!=m:
                flags.append(dict(id=p['id'],source=p['source'],value=p['x'],modified_z=z,
                                  why='screen' if z is not None else 'zero_MAD_check_resolution',
                                  leave_one_out_mean=mean(xx[:i]+xx[i+1:])))
        summary.append(dict(key=key,n=len(xx),mean=mean(xx),median=m,MAD=mad,flags=flags,
                            warning='few points' if len(xx)<5 else 'zero MAD' if not mad else None))
    traces=[]
    for key, pts in sorted(series.items()):
        pts.sort(key=lambda p:p['t'])
        if len(set(p['t'] for p in pts))!=len(pts): raise ValueError('unresolved repeated position')
        if len(pts)>1500: raise ValueError('use justified landmarks for pair counts')
        peak=max(pts,key=lambda p:p['x'])
        slopes=[dict(start=a['id'],end=b['id'],slope=(b['x']-a['x'])/(b['t']-a['t']))
                for a,b in zip(pts,pts[1:])]
        traces.append(dict(key=key,n=len(pts),peak=peak,net_change=pts[-1]['x']-pts[0]['x'],
                           decreasing_pairs=_order([pts]),slopes=slopes))
    return dict(threshold=cutoff,input_n=len(rows),missing=missing,groups=summary,series=traces)


def example():
    a=[dict(id='r'+str(i),source='simulated replicate '+str(i),metric='response',unit='a.u.',
            group='batchA',value=x) for i,x in enumerate([9,10,10,11,12,26,None])]
    return a+[dict(id='t'+str(i),source='simulated curve '+str(i),metric='fraction',unit='1',
                   series='A',position=i,value=x,lo=x-.02,hi=x+.02) for i,x in enumerate([.2,.6,.59,.45])]


if __name__=='__main__':
    arg=sys.argv[1]
    x=example() if arg=='--demo' else analyze(json.loads(open(arg,encoding='utf-8-sig').read()))
    print(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False))
