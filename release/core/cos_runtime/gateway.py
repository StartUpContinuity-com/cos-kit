"""Typed allowlist gateway; every service call has a fixed operation and fixed destination.
No generic proxy, shell, host paths, arbitrary SQL or secret retrieval.
"""
import base64,json,math,uuid,re,hashlib
from pathlib import Path
from .util import require,atomic,canonical,mutex
from .capabilities import check
from .controller import Controller

MAX=8*1024*1024

def b64(b):return base64.b64encode(b).decode()
def decode(x):
    require(isinstance(x,str) and len(x)<=MAX*2,'Invalid input size'); data=base64.b64decode(x,validate=True);require(0<len(data)<=MAX,'Invalid input size');return data

def multipart(data,name,field='files'):
    # Fixed filenames and fields; no user-controlled header interpolation.
    boundary='COS'+uuid.uuid4().hex
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+data+(f'\r\n--{boundary}--\r\n').encode()
    return b64(body),'multipart/form-data; boundary='+boundary

def shape(x,keys):require(isinstance(x,dict) and set(x)==set(keys),'Invalid operation fields')

def request_for(op,x):
    handler=op['handler']; s=op['service']; r={'host':s,'method':'GET','path':'/','kind':'http','max_bytes':16*1024*1024}; ext='json'
    if handler=='diagram':
        shape(x,['type','format','source']); require(x['type'] in ('mermaid','bpmn','excalidraw','plantuml','graphviz','c4plantuml') and x['format']=='png','Unsupported diagram format/type; PNG only in candidate')
        require(isinstance(x['source'],str) and 0<len(x['source'])<=256000,'Invalid diagram source');r.update(method='POST',path='/'+x['type']+'/png',body=b64(x['source'].encode()),headers={'Content-Type':'text/plain'}); ext='png'
    elif handler in ('pdf','docling','tika'):
        shape(x,['format','data_base64']);fmt=x['format']; require(fmt in ('pdf','docx','xlsx','pptx','odt','txt'),'Unsupported input format');data=decode(x['data_base64']);
        if handler=='pdf':
            require(fmt in ('docx','xlsx','pptx','odt'),'PDF conversion supports Office formats only');body,ct=multipart(data,'input.'+fmt);r.update(method='POST',path='/forms/libreoffice/convert',body=body,headers={'Content-Type':ct});ext='pdf'
        elif handler=='docling':
            body,ct=multipart(data,'input.'+fmt);r.update(method='POST',path='/v1/convert/file',body=body,headers={'Content-Type':ct})
        else:r.update(method='PUT',path='/tika',body=b64(data),headers={'Content-Type':'application/octet-stream','Accept':'text/plain'});ext='txt'
    elif handler in ('qdrant','ollama','opa'):
        shape(x,[]);r['path']={'qdrant':'/collections','ollama':'/api/tags','opa':'/health'}[handler]
    elif handler=='ocr':
        shape(x,['data_base64']);raw=decode(x['data_base64']);require(raw.startswith(b'%PDF-'),'Invalid PDF input');return {'data_base64':b64(raw)},'pdf'
    elif handler=='office':
        shape(x,['format','title','rows']);require(x['format'] in ('docx','xlsx','pptx'),'Invalid Office format');require(isinstance(x['title'],str) and len(x['title'])<=200,'Invalid title');require(isinstance(x['rows'],list) and len(x['rows'])<=1000,'Invalid rows');require(all(isinstance(row,list) and len(row)<=40 and all(isinstance(v,str) and len(v)<=2000 for v in row) for row in x['rows']),'Invalid cell values'); require(len(canonical(x))<=MAX,'Input too large');
        if x['format']=='pptx':require(len(x['title'])<=100 and all(len(' | '.join(row))<=180 and '\n' not in ' | '.join(row) and '\r' not in ' | '.join(row) for row in x['rows']),'Presentation title or row too long; split input')
        return {'handler':'office',**x},x['format']
    elif handler=='analytics':
        shape(x,['values']);require(isinstance(x['values'],list) and 0<len(x['values'])<=100000 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e100 for v in x['values']),'Invalid numeric array');return {'handler':'analytics',**x},'json'
    else:raise ValueError('Operation not implemented')
    return r,ext

class Gateway:
    def __init__(self,root,controller=None): self.root=Path(root); self.c=controller or Controller(root)
    def list(self):return self.c.data['operations']
    def invoke(self,operation,payload):
        check(self.root,'tools');op=next((o for o in self.list() if o['id']==operation),None)
        require(op and op['status']=='candidate','Operation unavailable or requires separate operator workflow')
        request,ext=request_for(op,payload);s=self.c.by[op['service']]
        with mutex(self.root,'tool-runtime.lock'):
            # Secondary fail-closed OPA policy on non-secret metadata; no fallback on outage.
            self.c.start('opa')
            decision=self.c.helper(self.c.by['opa'],{'host':'opa','port':8181,'kind':'http','method':'POST','path':'/v1/data/cos/gateway/allow','headers':{'Content-Type':'application/json'},'body':b64(canonical({'input':{'operation':operation,'effect':op['effect'],'external':False}})),'max_bytes':8192})
            require(decision.get('ok') is True and json.loads(base64.b64decode(decision['body'])).get('result') is True,'OPA policy denied or unavailable')
            if s['mode']=='job':out=self.c.job(s['id'],request)
            else:
                self.c.start(s['id']);request['port']=s['port'];out=self.c.helper(s,request);self.c.touch(s['id'])
            require(out.get('ok') is True,'Tool execution failed; no output released')
            raw=base64.b64decode(out.get('body',''),validate=True);require(len(raw)<=16*1024*1024,'Output exceeds limit')
            if ext=='png':require(raw.startswith(b'\x89PNG\r\n\x1a\n'),'Invalid PNG result')
            if ext=='pdf':require(raw.startswith(b'%PDF-'),'Invalid PDF result')
            if ext in ('docx','xlsx','pptx'):require(raw.startswith(b'PK\x03\x04'),'Invalid OOXML result')
            if ext=='json':json.loads(raw)
            # Candidate output is quarantined; no claim of complete content safety.
            rid=uuid.uuid4().hex; path=self.root/'quarantine/tool-results'/f'{rid}.{ext}';atomic(path,raw)
            meta={'operation':operation,'id':rid,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'state':'quarantined','file':str(path),'note':'Untrusted candidate output; independent review and authorisation required before release.'};atomic(path.with_suffix('.receipt.json'),canonical(meta));return {k:v for k,v in meta.items() if k!='file'}
