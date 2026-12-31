"""Structural regression checks using temporary synthetic data only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from delivery import verify,inventory,read

def write(p,x):p.write_text(json.dumps(x),encoding='utf8')

with TemporaryDirectory() as td:
    root=Path(td)
    source=root/'input'
    out=root/'output'
    source.mkdir()
    out.mkdir()
    case=source/'case.json'
    write(case,dict(case_id='T',version='v1',output_contract=dict(required=['plans'],properties={
         'plans':dict(type='array',minItems=1,items=dict(required=['cost','id'],properties={
              'cost':dict(type='number'),'state':dict(enum=['hold','reject'])}))})))
    manifest=dict(files=['totals.json'],ids=['v1'],id_keys=['id'],keys=['method'],checks=[
        dict(dest='/plans/0/cost',root='output',file='totals.json',source='/A~1B/~0total',atol=.01),
        dict(dest='/plans/0/id',root='input',file='case.json',source='/version')])
    write(out/'totals.json',{'A/B':{'~total':25}})
    record=dict(case_id='T',method='x',plans=[dict(cost=25,id='v1',state='hold')])
    assert 'case.json' in inventory(case)['files']
    def errors(v):
        write(out/'result.json',v)
        return verify(case,out,manifest)['errors']
    assert not errors(record)
    assert errors(dict(record,case_id='a'))
    assert errors(dict(record,plans=[]))
    assert errors(dict(record,plans='a'))
    assert errors(dict(case_id='T'))
    for change in [dict(id='v2'),dict(cost=25.1),dict(cost=True),dict(state='other')]:
        assert errors(dict(record,plans=[dict(record['plans'][0],**change)]))
    assert not errors(dict(record,plans=[dict(record['plans'][0],cost=25.001)]))
    (out/'totals.json').write_text('')
    assert errors(record)
    manifest['files']=['../input/case.json']
    assert any('outside' in str(e) for e in errors(record))
    for data in ['{"x":3,"x":2}','[NaN]','1e5000']:
        f=out/'invalid.json'
        f.write_text(data)
        try:read(f)
        except ValueError:pass
        else:raise AssertionError(data)
print('delivery checks OK')
