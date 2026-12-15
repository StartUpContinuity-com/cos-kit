"""Explicit operator-only local jobs. Never registered as agent-facing MCP tools."""
import base64,hashlib,json,os,uuid
from pathlib import Path
from .util import require,safe_path,read_json,atomic,canonical,mutex
from .capabilities import check
from .controller import Controller

def inventory(root):
    result={}
    for p in root.rglob('*'):
        safe_path(p)
        if p.is_dir():continue
        require(p.is_file(),'Nonregular backup source')
        rel=p.relative_to(root).as_posix()
        if rel=='snapshot-manifest.json':continue
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
        result[rel]=h.hexdigest()
    return result

def restic_snapshot(root,source,repository,password,initialise=False,controller=None):
    """Only backs up an already consistent, verified COS portable snapshot. No restore or prune."""
    root=Path(root).absolute();src=safe_path(source);repo=safe_path(repository)
    require(src.parent==root/'backups' and src.name.startswith('portable-') and src.is_dir(),'Select a COS portable snapshot, not live data')
    meta=read_json(src/'snapshot-manifest.json');require(meta and meta.get('complete') is True and inventory(src)==meta['files'],'Snapshot failed inventory check')
    require(repo.is_dir() and repo.stat().st_uid==os.getuid() and not repo.is_relative_to(root) and not root.is_relative_to(repo) and str(repo)!='/' and ':' not in str(repo) and ':' not in str(src),'Select an existing dedicated local repository directory outside COS')
    require(isinstance(password,str) and len(password)>=12 and '\n' not in password and '\r' not in password,'Invalid backup passphrase')
    if initialise:require(not any(repo.iterdir()),'Initialisation requires an empty directory')
    else:require((repo/'config').is_file(),'Not an existing Restic repository')
    check(root,'tools');ctl=controller or Controller(root)
    with mutex(root,'tool-runtime.lock'):
        s=ctl.allowed('restic');ctl.e.check();ctl.budget(s['memory_mb']);ref=ctl.image('restic')
        # Fixed command, no user interpolations. Password is stdin -> tmpfs and never argv/env/logs.
        script='umask 077; cat > /tmp/cos-password; exec restic --repo /repo --password-file /tmp/cos-password "$@"'
        def run(args):
            name=ctl.name('job-'+uuid.uuid4().hex[:12]);cmd=['run','--rm','-i','--name',name,*ctl.labels('job'),*ctl.flags(s,'none'),'--timeout=630','--volume',str(src)+':/source:ro','--volume',str(repo)+':/repo:rw','--entrypoint','/bin/sh',ref,'-c',script,'cos-restic',*args]
            ctl.e.run(cmd,data=password.encode(),timeout=600)
        if initialise:run(['init'])
        run(['backup','/source']);run(['check']);return {'backup':'completed and restic check passed','repository':str(repo),'source':str(src),'restore':'manual; no live database replacement'}

def notebook_job(root,path,expected,controller=None):
    p=safe_path(path);require(p.is_file() and p.stat().st_size<=2*1024*1024,'Invalid notebook file');raw=p.read_bytes();require(hashlib.sha256(raw).hexdigest()==expected,'Notebook changed after approval');nb=json.loads(raw);require(nb.get('nbformat')==4 and isinstance(nb.get('cells'),list) and len(nb['cells'])<=30,'Unsupported notebook')
    check(root,'tools');ctl=controller or Controller(root)
    with mutex(Path(root),'tool-runtime.lock'):
        out=ctl.job('jupyter',{'handler':'notebook','notebook':nb});require(out.get('ok') is True,'Notebook failed');data=base64.b64decode(out['body'],validate=True);require(len(data)<=16*1024*1024,'Notebook result exceeds limit');json.loads(data)
        rid=uuid.uuid4().hex;dest=Path(root)/'quarantine/tool-results'/f'{rid}.ipynb';atomic(dest,data);receipt={'id':rid,'operation':'notebook.execute','sha256':hashlib.sha256(data).hexdigest(),'state':'quarantined','file':str(dest)};atomic(dest.with_suffix('.receipt.json'),canonical(receipt));return {k:v for k,v in receipt.items() if k!='file'}
