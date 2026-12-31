"""Run each complete version separately. Minutes use a common origin."""
from booking import num, booking, counts, D
from collections import defaultdict
from itertools import combinations
import json, sys

areas = ['hypothesis','controls','resources','schedule','parameters','risk','approval']


def review(d):
    conflicts, pending, actions = [], [], []
    slots, used = defaultdict(list), defaultdict(D)
    times, fees, detail = {}, num(d['fixed']), {}
    if fees<0 or num(d['budget'])<0 or not d['tasks']:
        raise ValueError("empty program or negative costs")
    for k in areas:
        v=d.get('evidence',{}).get(k,{})
        if v.get('status')=='fail':
            conflicts.append([k,v.get('reason')])
        if v.get('status') not in ['pass','fail','na'] or not all(v.get(f) for f in ('source','reason')):
            pending.append(k)
    for task in d['tasks']:
        i=task['id']
        if i in times: raise ValueError('duplicate task')
        if not task.get('source'): pending.append(i+' source')
        m=task['machine']
        t=num(task['start'])
        b=booking(**task['run'])
        end=t+b['occupied_min']
        times[i]=(t,end)
        slots[m].append((i,t,end))
        fees+=b['fee']
        detail[i]=dict(**b,start=t,end=end,machine=m)
        windows=d['windows'].get(m)
        if windows is None: pending.append(m+' availability')
        elif not any(num(a)<=t and end<=num(z) for a,z in windows):
            conflicts.append([i,'outside slot',m,t,end])
        if end>num(d['deadline']): conflicts.append([i,'late',end-num(d['deadline'])])
        for name,qty in task['pull'].items():
            if num(qty)<0: raise ValueError('negative draw')
            used[name]+=num(qty)
            if name in d['stock']:
                item=d['stock'][name]
                if item.get('ready') is None: pending.append(name+' available time')
                elif t<num(item['ready']): conflicts.append([i,name,'not ready',num(item['ready'])-t])
    for task in d['tasks']:
        for parent in task.get('after',[]):
            if parent not in times: pending.append('unknown predecessor '+parent)
            elif times[parent][1]>times[task['id']][0]:
                conflicts.append([task['id'],'predecessor',parent,times[parent][1]-times[task['id']][0]])
    for machine, rows in slots.items():
        for (a,l,r),(b,u,v) in combinations(rows,2):
            if min(r,v)>max(l,u): conflicts.append([machine,'collision',a,b,min(r,v)-max(l,u)])
    for k,q in used.items():
        stock=d['stock'].get(k,{})
        if stock.get('amount') is None: pending.append(k+' stock')
        elif q>num(stock['amount']): conflicts.append([k,'short',q-num(stock['amount'])])
        if stock.get('unit_fee') is None: pending.append(k+' cost')
        elif num(stock['unit_fee'])<0: raise ValueError('negative fee')
        else: fees+=q*num(stock['unit_fee'])
    if fees>num(d['budget']): conflicts.append(['budget',fees-num(d['budget'])])
    return dict(version=d['version'],state='blocked' if conflicts else 'hold' if pending else 'checked',
                conflicts=conflicts,unconfirmed=sorted(set(pending)),known_cost=fees,
                used=dict(used),schedule=detail,evidence=d.get('evidence',{}))


def example():
    def job(name,start):
        return dict(id=name,machine='M',source='simulated slots',start=start,pull={'B':3},
                    run=dict(n=3,capacity=2,minutes=20,setup=5,quantum=30,rate=1))
    return dict(version='demo-v1',fixed=0,budget=130,deadline=110,windows={'M':[[0,110]]},
                tasks=[job('a',0),job('b',40)],stock={'B':dict(amount=5,unit_fee=2,ready=0)})


if __name__=='__main__':
    arg=sys.argv[1]
    x=example() if arg=='--demo' else review(json.loads(open(arg,encoding='utf-8-sig').read(),parse_float=D))
    print(json.dumps(x,ensure_ascii=False,default=str,indent=2))
