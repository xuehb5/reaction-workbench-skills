"""Cost and schedule complete candidates under a shared, source-labelled contract."""
import json, sys
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING
from collections import Counter, defaultdict
from itertools import product


def number(x, positive=False):
    a = D(str(x))
    if not a.is_finite() or a < 0 or (positive and not a):
        raise ValueError('expected nonnegative finite quantity')
    return a


def whole(x):
    v=number(x,True)
    if int(v)!=v: raise ValueError("expected positive integer count")
    return int(v)


def ceil_div(x,y):
    return int((D(x)/D(y)).to_integral_value(rounding=ROUND_CEILING))


def expand(axes):
    if not axes or not all(isinstance(v,list) and v for v in axes.values()):
        raise ValueError("empty domain")
    for values in product(*axes.values()):
        yield dict(zip(axes,values))


def schedule(c,p):
    """Serial order with earliest contiguous placement, separate billing per job."""
    conflict, pending, history, bill = [], [], [], []
    totals=defaultdict(D)
    counts=Counter()
    if not c.get('source') or not p.get('source'): pending.append('missing provenance')
    if not p.get('jobs'): pending.append('missing jobs')
    if not c.get('required'): pending.append('no minimum role counts supplied')
    for name, choices in c.get('domain',{}).items():
        if name not in p.get('settings',{}): pending.append('setting:'+name)
        elif p['settings'][name] not in choices: conflict.append(['outside_domain',name,p['settings'][name]])
    for rule in c.get('forbid',[]):
        if all(p.get('settings',{}).get(k)==v for k,v in rule.items()):
            conflict.append(['incompatible',rule])
    clock=number(c.get('start',0))
    total=number(c['fixed'])
    seen=set()
    for job in p.get('jobs',[]):
        jid=job['id']
        if jid in seen: raise ValueError('duplicate job id')
        seen.add(jid)
        n=0
        release=number(job.get('release',0))
        for group in job['groups']:
            qty=whole(group['n'])
            counts[group['role']]+=qty
            n+=qty
            for item,amount in group['per'].items():
                need=qty*number(amount)
                if not need: continue
                totals[item]+=need
                stock=c['materials'].get(item)
                if not stock or stock.get('available') is None or stock.get('ready') is None:
                    pending.append('unknown availability:'+item)
                    continue
                release=max(release,number(stock['ready']))
                if totals[item]>number(stock['available']):
                    if not stock.get('purchase'):
                        conflict.append(['inventory',item,jid,totals[item]-number(stock['available'])])
                    elif stock['purchase'].get('arrival') is None:
                        pending.append('unknown delivery:'+item)
                    else:
                        release=max(release,number(stock['purchase']['arrival']))
        if not n: raise ValueError('empty job')
        m=c['equipment'].get(job['device'])
        if m is None:
            pending.append('equipment:'+job['device'])
            clock=None
            continue
        batches=ceil_div(n,whole(m['capacity']))
        duration=number(job['cycle'],True)*batches+number(m['setup'])+number(m['cleanup'])
        quantum=number(m['quantum'],True)
        billed=quantum*ceil_div(duration,quantum)
        fee=number(m['fixed'])+billed*number(m['per_min'])
        total+=fee
        start=end=None
        if m.get('slots') is None:
            pending.append('missing slots:'+job['device'])
        elif clock is not None:
            earliest=max(release,clock+number(job.get('lag',0)))
            slots=sorted((number(a),number(b)) for a,b in m['slots'])
            if any(a>=b for a,b in slots): raise ValueError("invalid slot")
            start=next((max(a,earliest) for a,b in slots if max(a,earliest)+duration<=b),None)
            if start is None:
                longest=max([D(0)]+[b-max(a,earliest) for a,b in slots])
                conflict.append(['no_contiguous_slot',jid,duration-longest])
            else:
                end=start+duration
        else: pending.append('predecessor not placed:'+jid)
        history.append(dict(job=jid,n=n,batches=batches,duration=duration,billed=billed,
                            fee=fee,start=start,end=end,release=release))
        clock=end
    for role,n in c.get('required',{}).items():
        if counts[role]<whole(n): conflict.append(['missing_role',role,whole(n)-counts[role]])
    for item,q in totals.items():
        s=c['materials'].get(item)
        if not s or s.get('available') is None or s.get('per_unit') is None:
            pending.append('unknown cost or quantity:'+item)
            continue
        deficit=max(D(0),q-number(s['available']))
        cost=q*number(s['per_unit'])
        packs=0
        if deficit and s.get('purchase'):
            buy=s['purchase']
            packs=ceil_div(deficit,number(buy['size'],True))
            cost+=packs*number(buy['price'])
            if 'max_packs' in buy and packs>number(buy['max_packs']):
                conflict.append(['order_limit',item,packs-number(buy['max_packs'])])
        total+=cost
        bill.append(dict(item=item,used=q,unit=s['unit'],deficit=deficit,packs=packs,cost=cost))
    balance=number(c['budget'])-total
    if balance<0: conflict.append(['over_budget',-balance])
    slack=number(c['deadline'])-clock if clock is not None else None
    if slack is not None and slack<0: conflict.append(['late',-slack])
    for key in c.get('confirm',[]):
        state=p.get('confirmation',{}).get(key)
        if state is False: conflict.append(['denied',key])
        elif state is not True: pending.append('unconfirmed:'+key)
    conflict.extend(p.get('violations',[]))
    pending.extend(p.get('unknown',[]))
    state='blocked' if conflict else 'unresolved' if pending else 'eligible'
    return dict(id=p['id'],source=p.get('source'),settings=p.get('settings',{}),state=state,
                conflicts=conflict,unknown=sorted(set(pending)),counts=dict(counts),jobs=history,
                materials=bill,known_cost=total,balance=balance,finish=clock,slack=slack)


def audit(x):
    if not x['plans'] or len({p['id'] for p in x['plans']})!=len(x['plans']):
        raise ValueError("require distinct version IDs")
    rows=[schedule(x['contract'],p) for p in x['plans']]
    return dict(source=x['contract'].get('source'),rows=rows,
                eligible=[r['id'] for r in rows if r['state']=='eligible'],
                reason_counts=dict(Counter(str(c[0]) if isinstance(c,list) else str(c)
                                           for r in rows for c in r['conflicts'])))


if __name__=='__main__':
    x=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'),parse_float=D)
    print(json.dumps(audit(x),default=str,ensure_ascii=False,indent=2))
