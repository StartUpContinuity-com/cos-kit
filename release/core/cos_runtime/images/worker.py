"""Fixed operations; no eval, arbitrary commands, SQL or arbitrary filesystem paths."""
import base64,csv,io,json,math,sys

def result(data,ext):return {'ok':True,'body':base64.b64encode(data).decode(),'extension':ext}
def office(x):
    title=x['title']; rows=x['rows']; fmt=x['format']; buf=io.BytesIO()
    if fmt=='docx':
        from docx import Document
        d=Document();d.add_heading(title,0)
        for row in rows:d.add_paragraph(' | '.join(row))
        d.save(buf)
    elif fmt=='xlsx':
        from openpyxl import Workbook
        d=Workbook();w=d.active;w.title='Report';w.append([title])
        for row in rows:
            w.append(row)
            for c in w[w.max_row]:c.data_type='s' # Prevent formula injection.
        w['A1'].data_type='s';d.save(buf)
    elif fmt=='pptx':
        from pptx import Presentation
        # Never silently discard rows. Limit text per slide and paginate every row.
        from pptx.util import Pt
        lines=[' | '.join(row) for row in rows]
        if any(len(line)>180 or '\n' in line or '\r' in line for line in lines):raise ValueError('Presentation row too long; split input')
        d=Presentation();chunks=[lines[i:i+5] for i in range(0,len(lines),5)] or [[]]
        for index,chunk in enumerate(chunks,1):
            s=d.slides.add_slide(d.slide_layouts[1]);s.shapes.title.text=title if len(chunks)==1 else f'{title} ({index}/{len(chunks)})'
            text=s.placeholders[1].text_frame;text.word_wrap=True
            for i,line in enumerate(chunk):
                p=text.paragraphs[0] if i==0 else text.add_paragraph();p.text=line;p.font.size=Pt(18)
        d.save(buf)
    else:raise ValueError('Unsupported format')
    return result(buf.getvalue(),fmt)
def analytics(x):
    import duckdb
    vals=x['values']; c=duckdb.connect(':memory:',config={'enable_external_access':'false','threads':'1','memory_limit':'256MB'})
    try:
        r=c.execute('SELECT count(*), min(x), max(x), avg(x), sum(x) FROM unnest(?) AS t(x)',[vals]).fetchone()
        out=dict(zip(['count','min','max','mean','sum'],r));return result(json.dumps(out,allow_nan=False).encode(),'json')
    finally:c.close()
def main():
    x=json.loads(sys.stdin.buffer.read(16*1024*1024)); op=x['handler']
    if op=='office':return office(x)
    if op=='analytics':return analytics(x)
    if op=='notebook':
        import os,tempfile,nbformat
        from nbclient import NotebookClient
        # Notebook code is explicitly operator-approved, never an automatic agent tool.
        with tempfile.TemporaryDirectory(dir='/tmp') as work:
            os.environ['HOME']=work; os.environ['JUPYTER_RUNTIME_DIR']=work
            nb=nbformat.from_dict(x['notebook']);nbformat.validate(nb)
            client=NotebookClient(nb,timeout=30,kernel_name='python3',allow_errors=False,resources={'metadata':{'path':work}})
            client.execute();return result(nbformat.writes(nb).encode(),'ipynb')
    raise ValueError('Unknown worker operation')
if __name__=='__main__':
    try: print(json.dumps(main(),allow_nan=False))
    except Exception:print(json.dumps({'ok':False,'error':'Worker failed; inspect input or image qualification'}));sys.exit(0)
