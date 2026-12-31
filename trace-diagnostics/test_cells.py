"""Optional independent fixture writer for local regression. Requires openpyxl."""
from openpyxl import Workbook,load_workbook
import zipfile,tempfile
from pathlib import Path
from cells import extract

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    w=Workbook()
    for i in range(12):
        s=w.active if i==0 else w.create_sheet()
        s.title='run '+str(i+1)
        s['A1']='组'+str(i)
        s['B4']=0
        s['C4']=i+1
        s['D4']='=B4+C4'
        s['E4']='#DIV/0!'
        s['F4']=False
        s.merge_cells('A1:C1')
        if i==11:s.sheet_state='hidden'
    w.save(d/'sample.xlsx')
    with zipfile.ZipFile(d/'sample.xlsx') as a,zipfile.ZipFile(d/'test.xlsx','w') as b:
        for k in a.namelist():
            v=a.read(k)
            if k=='xl/worksheets/sheet1.xml':
                for tag in [b'<v></v>',b'<v />',b'<v/>']:
                    v=v.replace(b'</f>'+tag,b'</f><v>1</v>')
            b.writestr(k,v)
    seen=[]
    summary=extract(d/'test.xlsx',seen.append)
    book=load_workbook(d/'test.xlsx',data_only=True)
    assert [r['sheet'] for r in summary]==book.sheetnames
    assert len(summary)==12 and summary[-1]['visibility']=='hidden'
    for j,r in enumerate(summary):
        assert r['error_cells']==['E4'] and r['formula_without_value']==(['D4'] if j else [])
        records={x['cell']:x for x in seen if x['sheet']==r['sheet']}
        assert records['A1:C1']['kind']=='merge' and records['A1']['text']=='组'+str(j)
        assert records['B4']['raw']=='0' and records['F4']['kind']=='bool' and 'B3' not in records
        assert records['D4']['cached']==(book[r['sheet']]['D4'].value is not None)
        assert records['D4']['expression']=='B4+C4'
    book.close()
    print('12 worksheets, 12 formulas (1 cached), errors, merged regions, zeros, booleans and hidden tab OK')
