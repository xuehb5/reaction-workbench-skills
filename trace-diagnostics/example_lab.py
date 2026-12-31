"""Synthetic data and checks. Usage: python example_lab.py > lab.json"""
import json
from copy import deepcopy
from labcheck import run


def example():
    a=dict(id='beam-A',source='simulated trace',x_unit='mm',y_unit='N',
           windows=[[0,3],[0,4]],rows=[dict(row=i+1,x=i,y=y) for i,y in enumerate([0,2,4,6,5])])
    b=deepcopy(a)
    b['id']='beam-B'
    b['rows'][3]['x']=1
    c=deepcopy(a)
    c['id']='beam-C'
    c['rows'][2]['y']=None
    split=dict(id='s1',train=['z','w'],test=['u','v'],truth=dict(u=1,v=0),
               pred={'A':dict(u=1,v=0),'B':dict(u=0,v=0)})
    second=deepcopy(split)
    second.update(id='s2',train=['w','v'],test=['u','z'],truth=dict(u=1,z=0),
                  pred={'A':dict(u=1,z=1),'B':dict(u=1,z=0)})
    return dict(curves=[a,b,c],splits=[split,second],thresholds=[
        dict(source='simulated range',low=5,high=6,limit=5,op=op) for op in ['>=','>','<','<=']])


def test():
    d=example()
    v=run(d)
    assert len(v['traces'])==3 and v['failed_traces']==1
    a,b,_=v['traces']
    assert a['peak_rows'][0]['row']==4 and a['signed_trapezoid']==14.5
    assert [p['slope'] for p in a['windows']]==[2,1.4]
    assert b['reversed_at']==[4] and all('slope' not in p for p in b['windows'])
    assert [p['decision'] for p in v['decisions']]==['pass','ambiguous','fail','ambiguous']
    assert v['comparison']['macro_delta']==0
    assert v['comparison']['omit_one_split']=={'s1':-.5,'s2':.5}
    assert v['comparison']['repeated_test_ids']=={'u':2}
    d['splits'][0]['train'].append('u')
    try:run(d)
    except ValueError as e:assert 'overlap' in str(e)
    else:raise AssertionError('missed leakage')
    for a in range(-4,5):
        for b in range(-4,5):
            d=example()
            for r in d['curves'][0]['rows']:r['y']=a*r['x']+b
            for fit in run(d)['traces'][0]['windows']:
                assert fit['slope']==a and fit['intercept']==b


if __name__=='__main__':
    test()
    print(json.dumps(example(),indent=2))
