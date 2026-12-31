"""Synthetic scenario. Generates the complete editable input, never formal data."""
import json
from copy import deepcopy
from campaign import audit, expand

def sample():
    c=dict(source='simulated booking R1 + stock R2',budget=115,deadline=127,fixed=4,
           required=dict(sample=4,blank=1,validation=2),confirm=['clearance'],
           domain=dict(dose=[1,2],cycle=[12,16,20]),forbid=[dict(dose=2,cycle=20)],
           equipment={'M':dict(slots=[[0,60],[90,135]],capacity=2,setup=4,cleanup=1,
                               quantum=10,per_min=1,fixed=2)},
           materials={'B':dict(unit='mmol',available=8,ready=0,per_unit=0,
                               purchase=dict(arrival=80,size=3,price=12,max_packs=2))})
    plans=[]
    for i,s in enumerate(expand(c['domain']),1):
        def job(label,n):
            return dict(id=label,device='M',cycle=s['cycle'],
                        groups=[dict(role=label,n=n,per={'B':s['dose']})])
        first=job('sample',4)
        first['groups'].append(dict(role='blank',n=1,per={}))
        plans.append(dict(id='G'+str(i),source='simulated R3',settings=s,confirmation={'clearance':True},
                          jobs=[first,job('validation',2)]))
    return dict(contract=c,plans=plans)


def test():
    s=sample()
    r=audit(s)
    assert r['eligible']==['G1','G2','G4']
    g1,g2,g3,g4,g5,g6=r['rows']
    assert [g1['known_cost'],g2['known_cost'],g4['known_cost']]==[78,98,102]
    assert g1['finish']==58 and g2['finish']==111 and g4['finish']==107
    assert ['no_contiguous_slot','sample',5] in g3['conflicts']
    assert g4['materials'][0]['packs']==2
    assert ['over_budget',7] in g5['conflicts']
    assert any(i[0]=='incompatible' for i in g6['conflicts'])
    d=deepcopy(s)
    d['plans'][0]['jobs'].pop()
    d['plans'][1]['confirmation']={}
    d['contract']['materials']['B']['purchase']['arrival']=None
    a=audit(d)['rows']
    assert ['missing_role','validation',2] in a[0]['conflicts']
    assert a[1]['state']==a[3]['state']=='unresolved'
    d=deepcopy(s)
    d['contract']['budget']=77
    assert not audit(d)['eligible']
    for budget in range(70,131):
        s['contract']['budget']=budget
        expected=[k for k,v in [('G1',78),('G2',98),('G4',102),('G5',122)] if budget>=v]
        assert audit(s)['eligible']==expected


if __name__=='__main__':
    test()
    print(json.dumps(sample(),indent=2))
