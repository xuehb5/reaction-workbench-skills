from paired import demo,report
from random import Random
from fractions import Fraction
from math import isclose
from collections import Counter

d=demo()['splits']
x=report(d)
assert x['unique_tested']==4 and x['test_exposures']==10
assert x['pooled_delta']==.2 and x['equal_tested_id_delta']==-.25
d[0]['truth']['u']=0
try:report(d)
except ValueError as e:assert 'truth' in str(e)
else:raise AssertionError('truth mismatch accepted')

rng=Random(413)
for trial in range(128):
    ids=list('abcdefghij')
    truth={i:rng.randrange(3) for i in ids}
    folds=[]
    for j in range(5):
        test=rng.sample(ids,rng.randrange(1,10))
        folds.append(dict(id=j,train=sorted(set(ids)-set(test)),test=test,
            truth={i:truth[i] for i in test},pred={k:{i:rng.randrange(3) for i in test} for k in 'AB'}))
    counts=Counter(i for s in folds for i in s['test'])
    def rate(k,scheme):
        total=0
        for s in folds:
            for i in s['test']:
                if s['pred'][k][i]!=truth[i]:continue
                den={'fold':5*len(s['test']),'all':sum(counts.values()),'id':len(counts)*counts[i]}[scheme]
                total+=Fraction(1,den)
        return total
    x=report(folds)
    for mode,key in [('all','pooled_delta'),('fold','equal_split_delta'),('id','equal_tested_id_delta')]:
        assert isclose(rate('A',mode)-rate('B',mode),x[key],abs_tol=1e-14)
    for k in 'AB':
        assert sum(row['count'] for row in x['confusion_per_exposure'][k])==sum(counts.values())
print('128 independent weighted comparisons, sign flip, conflicting labels and confusion counts OK')
