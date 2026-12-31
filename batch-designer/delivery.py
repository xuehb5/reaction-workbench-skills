"""Read-only case inventory and deliverable checks. Python 3.10+, standard library."""
import argparse, hashlib, json, math
from pathlib import Path

def no_duplicates(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key "+k)
        d[k]=v
    return d

def read(p):
    def invalid(x):raise ValueError("non-finite number "+x)
    def real(z):
        v=float(z)
        return v if math.isfinite(v) else invalid(z)
    return json.loads(Path(p).read_text(encoding='utf-8-sig'),object_pairs_hook=no_duplicates,parse_constant=invalid,parse_float=real)

def leafs(x,loc=''):
    if isinstance(x,dict):it=x.items()
    elif isinstance(x,list):it=enumerate(x)
    else:
        yield loc,x
        return
    for k,v in it:
        key=str(k).replace('~','~0').replace('/','~1')
        yield from leafs(v,loc+'/'+key)

def facts(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(65536),b''):h.update(block)
    return dict(bytes=p.stat().st_size,sha256=h.hexdigest())

def in_dir(root,name):
    p=(root/name).resolve(strict=True)
    if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError("outside or nonfile "+str(name))
    return p

def inventory(path):
    case=read(path)
    root=path.parent
    files={}
    for p in sorted(root.rglob('*')):
        if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()):
            files[p.relative_to(root).as_posix()]=facts(p)
    return dict(case_id=case.get('case_id'),keys=list(case),files=files,output_contract=case.get('output_contract'))

def requirements(c):
    if isinstance(c,list) and all(isinstance(v,str) for v in c):return c
    if not isinstance(c,dict):return None
    for k in ('required','required_fields','required_keys'):
        if isinstance(c.get(k),list) and all(isinstance(v,str) for v in c[k]):return c[k]
    return None

def check_schema(c,x,path,errors,notes):
    if not isinstance(c,dict):return
    types=dict(string=str,number=(int,float),integer=int,boolean=bool,object=dict,array=list,null=type(None))
    ty=c.get('type')
    if isinstance(ty,str) and ty in types:
        if not isinstance(x,types[ty]) or (ty in ('number','integer') and isinstance(x,bool)):
            errors.append([path,'expected '+ty]);return
    if isinstance(c.get('enum'),list) and x not in c['enum']:errors.append([path,'not in enum'])
    if isinstance(x,dict):
        for k in requirements(c) or []:
            if k not in x:errors.append([path,'missing '+k])
            elif x[k] in (None,[],{},''):notes.append([path+'/'+k,'review empty required value'])
        if isinstance(c.get('properties'),dict):
            for k,v in c['properties'].items():
                if k in x:check_schema(v,x[k],path+'/'+k,errors,notes)
    if isinstance(x,list):
        if isinstance(c.get('minItems'),int) and len(x)<c['minItems']:errors.append([path,'short array'])
        for j,v in enumerate(x):check_schema(c.get('items'),v,path+'/'+str(j),errors,notes)

def verify(path,output,manifest):
    case=read(path)
    result=read(output/'result.json')
    errors,notes=[],[]
    if 'case_id' not in case or result.get('case_id')!=case['case_id']:errors.append(['case_id','missing or mismatch'])
    c=case.get('output_contract')
    if requirements(c) is None:notes.append(['contract','read contract manually; explicit required keys not detected'])
    if isinstance(c,list):c={'required':requirements(c)}
    check_schema(c,result,'',errors,notes)
    for k in manifest.get('keys',[]):
        if k not in result:errors.append([k,'missing explicit key'])
    files={}
    for name in manifest.get('files',[]):
        try:
            p=in_dir(output,name)
            files[name]=facts(p)
            if not files[name]['bytes']:errors.append([name,'empty'])
        except (OSError,ValueError):errors.append([name,'missing or outside output'])
    ids=manifest.get('ids',[])
    if ids:
        keys=set(manifest['id_keys'])
        found=[str(v) for loc,v in leafs(result) if loc.split('/')[-1] in keys]
        for i in ids:
            if str(i) not in found:errors.append([i,'ID not in declared ID fields'])
    for r in manifest.get('checks',[]):
        # Bind a specific result JSON pointer to a separate JSON artifact / input value.
        try:
            target=dict(leafs(result))[r['dest']]
            origin=path.parent if r['root']=='input' else output if r['root']=='output' else None
            if origin is None:raise ValueError('root')
            data=read(in_dir(origin,r['file']))
            v=dict(leafs(data))[r['source']]
            if 'atol' in r:
                tol=r['atol']
                if any(type(a) not in (float,int) for a in (tol,target,v)) or not 0<=abs(target-v)<=tol:
                    errors.append([r['dest'],'numeric mismatch',target,v])
            elif type(target)!=type(v) or target!=v:errors.append([r['dest'],'mismatch',target,v])
        except (KeyError,OSError,ValueError):errors.append([r,'unresolved pointer or file'])
    return dict(errors=errors,review=notes,verified_files=files,scope='structural subset and declared value checks; review meaning, units, omitted requirements and figures separately')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('case',type=Path)
    p.add_argument('output',type=Path,nargs='?')
    p.add_argument('manifest',type=Path,nargs='?')
    a=p.parse_args()
    report=inventory(a.case) if a.output is None else verify(a.case,a.output,read(a.manifest) if a.manifest else {})
    print(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
    if report.get('errors'):raise SystemExit(1)

if __name__=='__main__':main()
