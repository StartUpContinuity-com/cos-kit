"""Bounded internal HTTP/TCP client. No arbitrary URL, redirect or filesystem access."""
import sys,json,http.client,socket,base64,re

def main():
    x=json.loads(sys.stdin.buffer.read(32*1024*1024)); host=x['host']; port=x['port']; path=x['path']; method=x['method']; limit=x.get('max_bytes',16*1024*1024)
    if not re.fullmatch(r'[a-z][a-z0-9-]*',host) or not isinstance(port,int) or not 1<=port<=65535 or not path.startswith('/') or path.startswith('//') or any(ord(c)<32 for c in path) or method not in ('GET','POST','PUT') or not 1<=limit<=16*1024*1024:raise ValueError('Invalid request')
    if x.get('kind')=='tcp':
        with socket.create_connection((host,port),timeout=10):pass
        return {'ok':True}
    body=base64.b64decode(x.get('body',''),validate=True);headers=x.get('headers',{})
    if set(headers)-{'Content-Type','Accept'}:raise ValueError('Header not permitted')
    c=http.client.HTTPConnection(host,port,timeout=120)
    try:
        c.request(method,path,body=body if method!='GET' else None,headers=headers);r=c.getresponse(); data=r.read(limit+1)
        if len(data)>limit:raise ValueError('Response too large')
        return {'ok':200<=r.status<300,'status':r.status,'body':base64.b64encode(data).decode(),'content_type':r.getheader('Content-Type','application/octet-stream')[:200]}
    finally:c.close()
if __name__=='__main__':
    try: print(json.dumps(main()))
    except Exception:print(json.dumps({'ok':False,'error':'Internal tool request failed'}));sys.exit(0)
