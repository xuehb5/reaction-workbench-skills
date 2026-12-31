from switches import path,example
import random
assert path(**example())['selected']==['B']
rng=random.Random(902)
total=0
for _ in range(40):
    rows=[]
    for j in range(18):
        c=rng.randrange(10)
        y=rng.randrange(10)
        rows.append(dict(id=str(j),cost=[c,c+1],response=[y,y+1],time=rng.randrange(4),
                         fixed='pass' if j%5 else 'unknown',source='simulation'))
    x=path(rows,[['time','min'],['cost','min']],5,5)
    for mode in ('budget_ascending','target_descending'):
        for tick in range(23):
            value=tick/2
            budget=mode=='budget_ascending'
            cap=value if budget else 5
            target=5 if budget else value
            chosen=[]
            for event in x[mode]:
                z=event['boundary']
                if (z<=value if budget else z>=value):chosen=event['winner']
            ok=[r for r in rows if r['fixed']=='pass' and r['cost'][1]<=cap and r['response'][0]>=target]
            key=lambda r:(r['time'],r['cost'][1])
            direct=sorted(r['id'] for r in ok if key(r)==min(map(key,ok)))
            assert direct==chosen
            if value==5:assert direct==x['selected']
            total+=1
print(total,'pointwise checks, including ties, empty sets, exact boundaries and held plans')
