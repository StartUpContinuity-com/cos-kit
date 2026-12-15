import contextlib, fcntl, hashlib, json, os, pathlib, re, tempfile
from pathlib import Path

ID=re.compile(r'[a-z][a-z0-9-]{0,63}\Z')

def require(ok, message):
    if not ok: raise ValueError(message)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()

def safe_path(p):
    p=Path(p).absolute()
    for q in (p,*p.parents):
        require(not q.is_symlink(), 'Symlink refused')
    return p

def private_dir(p):
    p=safe_path(p); p.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(p.is_dir() and p.stat().st_uid==os.getuid(),'Directory ownership mismatch')
    os.chmod(p,0o700); return p

def read_json(p, default=None):
    p=safe_path(p)
    if not p.exists(): return default
    require(p.is_file() and p.stat().st_size<16*1024*1024,'Invalid state file')
    return json.loads(p.read_text())

def atomic(p, data):
    p=safe_path(p); private_dir(p.parent)
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.cos-')
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,p)
        d=os.open(p.parent,os.O_DIRECTORY); os.fsync(d); os.close(d)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def write_json(p, data): atomic(p,canonical(data)+b'\n')

@contextlib.contextmanager
def mutex(root,name):
    private_dir(root); p=safe_path(root/name)
    fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise ValueError('COS operation busy; retry later') from None
        yield
    finally: os.close(fd)
