"""Enumerate authorised single or compound edits without changing any audit rules."""
from copy import deepcopy
from itertools import combinations
import json, sys
from pathlib import Path
from review import review, example, areas, num


def search(data):
    source=data['original']
    edits=data['options']
    if len(edits)>12 or len(set(e['id'] for e in edits))!=len(edits):
        raise ValueError('use up to 12 unique alternatives')
    for e in edits:
        if not e.get('authority') or not e.get('changes'):
            raise ValueError('Each change must have a planning source')
        for c in e['changes']:
            path=c['path']
            if not (len(path)==3 and path[0]=='tasks' and path[2]=='start'):
                raise ValueError('Only declared start-time edits allowed')
            if not isinstance(path[1],int) or path[1] not in range(len(source['tasks'])):
                raise ValueError('bad index')
            task=source['tasks'][path[1]]
            if c['task']!=task['id'] or num(c['old'])!=num(task['start']) or num(c['new'])<0:
                raise ValueError('wrong version, old value or invalid start')
    attempts=[]
    for k in range(len(edits)+1):
        for bundle in combinations(edits,k):
            trial=deepcopy(source)
            changes=[c for e in bundle for c in e['changes']]
            if len({tuple(c['path']) for c in changes})!=len(changes): continue
            for c in changes: trial['tasks'][c['path'][1]]['start']=c['new']
            report=review(trial)
            attempts.append(dict(edits=[e['id'] for e in bundle],changes=changes,
                                 displacement=sum(abs(num(c['new'])-num(c['old'])) for c in changes),
                                 verification=report))
    def best(state):
        selected=[a for a in attempts if a['verification']['state']==state]
        if not selected:return []
        def cost(a):return len(a['changes']),a['displacement']
        low=min(map(cost,selected))
        return [a['edits'] for a in selected if cost(a)==low]
    return dict(version=source['version'],tested=len(attempts),checked=best('checked'),
                conditional=best('hold'),attempts=attempts)


def fixture():
    s=example()
    s['budget']=132
    s['stock']['B']['amount']=6
    s['tasks'][1]['after']=['a']
    def option(i,new):
        return dict(id='start-'+str(new),authority='simulated authorised alternatives',
                    changes=[dict(task='b',path=['tasks',i,'start'],old=40,new=new)])
    return dict(original=s,options=[option(1,t) for t in [44,45,50,70]])


if __name__=='__main__':
    if sys.argv[1]=='--demo':
        d=fixture()
        r=search(d)
        assert r['tested']==5 and r['conditional']==[['start-45']] and r['checked']==[]
        d2=deepcopy(d)
        d2['original']['evidence']={k:dict(status='pass',reason='test',source='simulation') for k in areas}
        assert search(d2)['checked']==[['start-45']]
        d2['original']['budget']=131
        assert not search(d2)['checked']
        print(json.dumps(d,indent=2))
    else:
        d=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'),parse_float=num)
        print(json.dumps(search(d),default=str,ensure_ascii=False,indent=2))
