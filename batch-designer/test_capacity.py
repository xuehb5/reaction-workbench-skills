from capacity import inspect,example
from random import Random

r=Random(621)
d=example()
assert inspect(**d)['excess_unit_minutes']=={'operator':5}
d['jobs'][1].update(start=25,end=45)
assert inspect(**d)['status']=='fits_declared_resources'
d['calendars']['operator']=None
assert inspect(**d)['status']=='hold'
for j in range(300):
    c={k:[[0,10,r.randrange(4)],[12,40,r.randrange(4)],[40,60,r.randrange(4)]] for k in ('M','P')}
    jobs=[]
    for i in range(r.randrange(1,9)):
        a=r.randrange(60)
        jobs.append(dict(id=str(i),start=a,end=a+r.randrange(1,21),source='simulated',
                         needs=dict(M=r.randrange(1,4),P=1)))
    x=inspect(c,jobs)
    for k,slots in c.items():
        expected=0
        for t in range(81):
            cap=sum(v for a,b,v in slots if a<=t<b)
            needs={e['id']:e['needs'][k] for e in jobs if e['start']<=t<e['end']}
            expected+=max(sum(needs.values())-cap,0)
            spans=[s for s in x['spans'] if s['resource']==k and s['start']<=t<s['end']]
            if needs:assert len(spans)==1 and spans[0]['active']==needs and spans[0]['capacity']==cap
            else:assert not spans
        assert expected==x['excess_unit_minutes'].get(k,0)
print('300 schedules, 2 resources, 81 minute positions each checked independently')
