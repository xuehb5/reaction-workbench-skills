"""Cross-check against independent hand constraints, including budgets with no solution."""
from witness import demo,solve,test
from itertools import product

def run():
    checks=0
    for money,limit in product(range(49,112),[20,30,50,60,99]):
        p=demo()
        p['spec']['cost']['bound']=money
        p['spec']['time']['bound']=limit
        x=solve(**p)
        ok=[(n,t) for n,t in product([1,2,3],[10,20,30]) if n>=2 and 20*n+t<=money-20 and n*t<=limit-10]
        def ids(z):return {f'{n}x{t}' for n,t in z}
        assert x['passed']==len(ok) and x['failed']==9-len(ok)
        assert set(x['winner'])==ids([(n,t) for n,t in ok if t==max(u for _,u in ok)])
        assert bool(x['irreducible_conflict'])==bool(not ok)
        for i,n0,t0 in [(0,1,10),(5,2,30),(8,3,30)]:
            score=lambda n,t:(int(n!=n0)+int(t!=t0),-t)
            expect=[(n,t) for n,t in ok if score(n,t)==min(score(*pair) for pair in ok)]
            assert ids(expect)=={r['id'] for r in x['nearest_allowed']['original-'+str(i)]}
        core=set(x['irreducible_conflict'])
        if core:
            stops=[set(r['failed']) for r in x['rows'][:9]]
            assert all(core & s for s in stops)
            assert all(any(core & s=={k} for s in stops) for k in core)
        checks+=1
    p=demo()
    for r in p['rows']:r['computed']['ready']=None
    x=solve(**p)
    assert x['held']==2 and not x['winner'] and not x['irreducible_conflict']
    assert test(dict(op='<',bound=3),3)[0]=='fail'
    assert test(dict(op='>=',bound=3),[2,3])[0]=='unknown'
    assert test(dict(op='==',bound=1),[1,1])[0]=='pass'
    p=demo()
    p['rows'][-1]['editable']=['d']
    assert not solve(**p)['nearest_allowed']['original-8']
    print("independent grid checks",checks,"plus scope, missing evidence and threshold tests")

if __name__=='__main__':run()
