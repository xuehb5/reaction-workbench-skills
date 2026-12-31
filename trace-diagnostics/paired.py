"""Paired accuracy on possibly overlapping test partitions. Descriptive only."""
from collections import Counter,defaultdict
from statistics import mean
from itertools import combinations
from labcheck import compare
from pathlib import Path
import json,sys

def report(splits):
    base=compare(splits)
    a,b=base['order']
    rows=defaultdict(list)
    truths={}
    confusion={a:Counter(),b:Counter()}
    for s in splits:
        for i in s['test']:
            y=s['truth'][i]
            if y is None or y!=truths.setdefault(i,y):raise ValueError('missing or inconsistent truth '+i)
            pair=[s['pred'][k][i] for k in (a,b)]
            if None in pair:raise ValueError('missing prediction '+i)
            for k,v in zip((a,b),pair):confusion[k][y,v]+=1
            rows[i].append(dict(split=s['id'],pred=pair,delta=int(pair[0]==y)-int(pair[1]==y)))
    overlap=[dict(first=u['id'],second=v['id'],test_ids=sorted(set(u['test'])&set(v['test'])))
            for u,v in combinations(splits,2)]
    by_id=[]
    for i,values in rows.items():
        diffs=[v['delta'] for v in values]
        by_id.append(dict(id=i,truth=truths[i],n=len(values),mean_delta=mean(diffs),
                          reversal=min(diffs)<0<max(diffs),observations=values))
    total=sum(r['n'] for r in by_id)
    equal=mean(r['mean_delta'] for r in by_id)
    pooled=sum(v['delta'] for r in by_id for v in r['observations'])/total
    by_class=defaultdict(list)
    for r in by_id:by_class[r['truth']].append(r['mean_delta'])
    return dict(split_results=base,by_id=by_id,overlap=overlap,unique_tested=len(rows),
                test_exposures=total,pooled_delta=pooled,equal_tested_id_delta=equal,
                equal_split_delta=base['macro_delta'],
                classes=[dict(label=k,unique_tested=len(x),equal_id_delta=mean(x)) for k,x in by_class.items()],
                confusion_per_exposure={k:[dict(actual=y,predicted=v,count=n) for (y,v),n in c.items()]
                                        for k,c in confusion.items()})

def demo():
    result=[]
    for j,i in enumerate(['v','w','x','v','w']):
        ids=['u',i]
        result.append(dict(id='fold'+str(j),train=sorted(set('uvwxyz')-set(ids)),test=ids,
            truth={'u':1,i:0},pred={'A':{'u':1,i:1 if j<3 else 0},'B':{'u':0,i:0}}))
    return dict(splits=result)

if __name__=='__main__':
    x=sys.argv[1]
    data=demo() if x=='--demo' else report(json.loads(Path(x).read_text(encoding='utf-8-sig'))['splits'])
    print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))
