import random
from fractions import Fraction as F
from sensitivity import compare,demo
from math import isclose

d=demo()
assert compare(d)['crossing']['strict']==['0','2','3']
assert compare(d)['b_minus_a']['block_equal_mean']==-.5
random.seed(831)
for n in range(1,101):
    d['rows']=[dict(id=str(i),source="synthetic",block=i%7,a=random.randint(-10,10),b=random.randint(-10,10)) for i in range(n)]
    out=compare(d)
    changes=[r['b']-r['a'] for r in d['rows']]
    fixed=F(sum(changes),n)
    s=out['b_minus_a']
    assert isclose(s['mean'],fixed)
    reverse=0
    for z in s['remove_block']:
        sub=changes[z['omit']::7]
        expect=F(sum(changes)-sum(sub),n-len(sub))
        assert isclose(z['mean'],expect)
        assert z['reversal']==(expect*fixed<0)
    expected={str(i) for i,r in enumerate(d['rows']) if min(r['a'],r['b'])<=5<max(r['a'],r['b'])}
    assert expected==set(out['crossing']['strict'])
    assert len(s['remove_block'])==(min(7,n) if n>1 else 0)
print('100 paired tables: threshold crossings, leave-block-out and sign checks OK')
