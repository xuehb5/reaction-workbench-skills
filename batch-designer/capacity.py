"""Check simultaneous integer resource bookings on half-open intervals."""
from collections import defaultdict
import json,sys
from pathlib import Path

def minute(v):
    if type(v)!=int or v<0:raise ValueError('need nonnegative integer time or count')
    return v

def inspect(calendars,jobs):
    events=defaultdict(lambda:defaultdict(list))
    ids=set()
    missing=[]
    for name,slots in calendars.items():
        last=0
        if slots is None:continue
        for a,b,n in sorted(slots):
            if not last<=minute(a)<minute(b):raise ValueError('overlap or invalid calendar')
            last=b
            events[name][a].append((None,minute(n)))
            events[name][b].append((None,-n))
    if not jobs:raise ValueError('empty schedule')
    for job in jobs:
        i=job['id']
        if not i or i in ids:raise ValueError('missing/duplicate job')
        ids.add(i)
        if not job.get('source') or not job['needs']:missing.append(dict(id=i,reason='source or resource demands absent'))
        a,b=minute(job['start']),minute(job['end'])
        if a>=b:raise ValueError('empty interval')
        for name,n in job['needs'].items():
            if not minute(n):raise ValueError('expected positive simultaneous units')
            if calendars.get(name) is None:
                missing.append(dict(id=i,resource=name,reason='unknown availability'))
                continue
            events[name][a].append((i,n))
            events[name][b].append((i,-n))
    spans=[]
    over=defaultdict(int)
    for name,ev in events.items():
        active={}
        cap=0
        previous=None
        for t,deltas in sorted(ev.items()):
            if previous is not None and active:
                demand=sum(active.values())
                spans.append(dict(resource=name,start=previous,end=t,capacity=cap,
                                  demand=demand,slack=cap-demand,active=dict(active)))
                if demand>cap:over[name]+=(t-previous)*(demand-cap)
            for i,n in deltas:
                if i is None:cap+=n
                elif n<0:del active[i]
                else:active[i]=n
            previous=t
        if active or cap:raise ArithmeticError('unclosed interval')
    return dict(status='blocked' if over else 'hold' if missing else 'fits_declared_resources',
                excess_unit_minutes=dict(over),missing=missing,spans=spans)

def example():
    def job(i,a,b):
        return dict(id=i,source='simulated rota',start=a,end=b,needs=dict(room=1,operator=1))
    return dict(calendars=dict(room=[[0,60,2]],operator=[[0,30,1],[30,60,2]]),
                jobs=[job('blank',0,25),job('screen',20,40),job('validation',40,60)])

if __name__=='__main__':
    a=sys.argv[1]
    data=example() if a=='--demo' else inspect(**json.loads(Path(a).read_text(encoding='utf-8-sig')))
    print(json.dumps(data,indent=2,ensure_ascii=False))
