"""Read raw OOXML cell locations without evaluating formulas or external links."""
from xml.etree import ElementTree as Tree
import posixpath, json, sys, zipfile, re
from collections import Counter

def value(node):
    return ''.join(e.text or '' for e in node.iter() if e.tag.endswith('}t'))

def read_sheet(z,path,shared):
    with z.open(path) as f:
        for event,c in Tree.iterparse(f,events=['end']):
            tag=c.tag.split('}')[-1]
            if tag not in ('c','row','mergeCell'):continue
            if tag=='mergeCell':
                yield dict(kind='merge',cell=c.get('ref'))
            if tag=='c':
                loc=c.get('r')
                if not loc or not re.fullmatch('[A-Z]+[1-9][0-9]*',loc):raise ValueError('check cell address')
                v=c.find('{*}v')
                formula=c.find('{*}f')
                raw=None if v is None else v.text
                ty=c.get('t','n')
                rec=dict(cell=loc,style=c.get('s'),data_type=ty,raw=raw)
                if formula is not None:
                    rec.update(kind='formula',expression=formula.text,attributes=formula.attrib,
                               cached=raw is not None,cache_error=ty=='e')
                elif ty=='inlineStr':rec.update(kind='text',text=value(c))
                elif raw is None:rec.update(kind='blank')
                elif ty=='s':
                    j=int(raw)
                    if not 0<=j<len(shared):raise ValueError('bad shared string')
                    rec.update(kind='text',text=shared[j])
                elif ty=='e':rec.update(kind='error')
                else:rec.update(kind={'n':'number','d':'date','b':'bool','str':'text'}.get(ty,'other'))
                yield rec
            c.clear()

def extract(path,emit):
    with zipfile.ZipFile(path) as z:
        wb=Tree.fromstring(z.read('xl/workbook.xml'))
        rels=Tree.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        def target(t):
            p=posixpath.normpath(posixpath.join('xl',t)).lstrip('/')
            if not p.startswith('xl/'):raise ValueError('unexpected worksheet part')
            return p
        links={r.get('Id'):target(r.get('Target')) for r in rels
               if r.get('TargetMode')!='External' and r.get('Type','').endswith('/worksheet')}
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            shared=[value(s) for s in Tree.fromstring(z.read('xl/sharedStrings.xml'))]
        out=[]
        for sh in wb.findall('{*}sheets/{*}sheet'):
            name=sh.get('name')
            rid=next((v for k,v in sh.attrib.items() if k.endswith('}id')),None)
            if rid not in links:
                out.append(dict(sheet=name,status='unresolved_or_nonworksheet'))
                continue
            count=Counter()
            miss=[]
            errors=[]
            for rec in read_sheet(z,links[rid],shared):
                count[rec['kind']]+=1
                if rec.get('cached') is False:miss.append(rec['cell'])
                if rec['kind']=='error' or rec.get('cache_error'):errors.append(rec['cell'])
                emit(dict(sheet=name,**rec))
            out.append(dict(sheet=name,visibility=sh.get('state','visible'),counts=dict(count),
                            formula_without_value=miss,error_cells=errors))
        if not out:raise ValueError('workbook contains no readable sheet listing')
        return out

if __name__=='__main__':
    with open(sys.argv[2],'x',encoding='utf8') as f:
        sheets=extract(sys.argv[1],lambda r:f.write(json.dumps(r,ensure_ascii=False)+'\n'))
    print(json.dumps(sheets,indent=2,ensure_ascii=False))
