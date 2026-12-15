"""Rootless Podman lifecycle; private networks; explicit, reviewed image locks.
No pull on startup, no global pruning, no container deletion without ownership.
"""
import json,os,platform,re,secrets,shutil,subprocess,time,uuid,base64,selectors
from pathlib import Path
from .util import require,private_dir,safe_path,read_json,write_json,mutex
from .catalogue import load,validate

class Engine:
    def __init__(self):
        self.exe=shutil.which('podman'); require(self.exe,'Podman unavailable; run tool prerequisites')
    def run(self,args,data=None,timeout=60,allow_failure=False):
        env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','XDG_RUNTIME_DIR','XDG_CONFIG_HOME','DBUS_SESSION_BUS_ADDRESS','LANG','LC_ALL','TERM','TMPDIR')}
        # Bound stdout and stderr while they are being produced; do not write secrets to temp files.
        command=[self.exe,*args]; proc=subprocess.Popen(command,stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        out=bytearray(); err_count=0; pending=memoryview(data or b''); deadline=time.monotonic()+timeout
        try:
            with selectors.DefaultSelector() as sel:
                for f,label in ((proc.stdout,'out'),(proc.stderr,'err')):
                    os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,label)
                if proc.stdin:
                    if pending:os.set_blocking(proc.stdin.fileno(),False);sel.register(proc.stdin,selectors.EVENT_WRITE,'in')
                    else:proc.stdin.close()
                while sel.get_map():
                    remaining=deadline-time.monotonic()
                    if remaining<=0:raise subprocess.TimeoutExpired(command,timeout)
                    for key,_ in sel.select(min(remaining,0.25)):
                        f=key.fileobj
                        if key.data=='in':
                            try:n=os.write(f.fileno(),pending[:65536]);pending=pending[n:]
                            except BrokenPipeError:pending=memoryview(b'')
                            except BlockingIOError:continue
                            if not pending:sel.unregister(f);f.close()
                            continue
                        try:chunk=os.read(f.fileno(),65536)
                        except BlockingIOError:continue
                        if not chunk:sel.unregister(f);f.close();continue
                        if key.data=='out':
                            out.extend(chunk);require(len(out)<=32*1024*1024,'Tool response exceeded limit')
                        else:
                            err_count+=len(chunk);require(err_count<=4*1024*1024,'Tool diagnostic stream exceeded limit')
                code=proc.wait(timeout=max(0.1,deadline-time.monotonic()))
            if code and not allow_failure:raise ValueError('Podman operation failed: '+args[0]+' (exit '+str(code)+'); raw output suppressed')
            return subprocess.CompletedProcess(command,code,bytes(out),b'')
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            for f in (proc.stdin,proc.stdout,proc.stderr):
                if f and not f.closed:f.close()

    def check(self):
        require(os.geteuid()!=0,'Rootful COS execution refused')
        info=json.loads(self.run(['info','--format','json']).stdout)
        host=info.get('host',{})
        require(host.get('security',{}).get('rootless') is True,'Podman must be rootless')
        require(host.get('serviceIsRemote') is not True and platform.system()=='Linux','Remote Podman/Podman Machine requires separate qualification')
        return True

class Controller:
    def __init__(self,root,engine=None):
        self.root=Path(root); self.data=load(); self.by={s['id']:s for s in self.data['services']}; self.engine=engine
        self.path=self.root/'config/tool-runtime.json'; self.lockpath=self.root/'config/tool-images.json'
    @property
    def e(self):
        if self.engine is None:self.engine=Engine()
        return self.engine
    def config(self):
        cfg=read_json(self.path)
        require(cfg is not None,'Tool runtime not configured; run tool configure')
        require(re.fullmatch(r'[a-f0-9]{12}',cfg['instance']) and cfg['profile'] in self.data['profiles'],'Invalid tool runtime state')
        require(set(cfg['enabled'])<=set(self.data['profiles'][cfg['profile']]['services']),'Invalid service selection')
        return cfg
    def configure(self,profile):
        require(profile in self.data['profiles'],'Unknown profile')
        existing=read_json(self.path)
        if existing: require(existing['profile']==profile,'Profile changes require reviewed reconfiguration; existing state preserved'); return existing
        cfg={'schema':1,'instance':secrets.token_hex(6),'profile':profile,'enabled':[n for n in self.data['profiles'][profile]['services'] if self.by[n]['qualification']!='blocked']}
        write_json(self.path,cfg); return cfg
    def name(self,n): return 'cos-'+self.config()['instance']+'-'+n
    def labels(self,n):return ['--label','io.cos.instance='+self.config()['instance'],'--label','io.cos.service='+n]
    def inspect(self,n,network=False):
        kind='network' if network else 'container'; r=self.e.run([kind,'inspect',self.name(n)],allow_failure=True)
        if r.returncode:
            # Distinguish missing object from engine failure.
            exists=self.e.run([kind,'exists',self.name(n)],allow_failure=True)
            require(exists.returncode==1,'Unable to determine managed object state');return None
        obj=json.loads(r.stdout)[0]; labels=obj.get('labels',{}) if network else obj.get('Config',{}).get('Labels',{})
        require(labels.get('io.cos.instance')==self.config()['instance'] and labels.get('io.cos.service')==n,'Object ownership conflict; no changes made')
        if network:require(obj.get('internal') is True,'Network not isolated; no changes made')
        return obj
    def image(self,n):
        lock=read_json(self.lockpath,{})
        require(lock.get('schema')==1,'No reviewed image lock configured')
        require(lock.get('platform')=='linux/'+({'x86_64':'amd64','aarch64':'arm64'}.get(platform.machine(),platform.machine())),'Image lock platform mismatch')
        entry=lock.get('images',{}).get(n,{})
        ref=entry.get('reference',''); require(isinstance(ref,str),'Image lock missing')
        repo=self.by[n]['repository']
        pattern=r'sha256:[a-f0-9]{64}' if self.by[n]['image_kind']=='local' else re.escape(repo)+r'@sha256:[a-f0-9]{64}'
        require(re.fullmatch(pattern,ref) and entry.get('qualification')=='operator-approved','Image not pinned and approved: '+n)
        return ref
    def install_lock(self,path):
        data=read_json(path); require(data and data.get('schema')==1,'Invalid image lock')
        require(set(data.get('images',{}))<=set(self.by),'Unknown service in lock')
        # Lock is operator input, not a publisher signature or qualification certificate.
        require(not self.lockpath.exists(),'Image lock already exists; reviewed rotation required')
        write_json(self.lockpath,data); return {'installed':True,'warning':'Operator review does not establish upstream provenance; live qualification still required.'}
    def allowed(self,n):
        require(n in self.by,'Unknown service'); cfg=self.config(); s=self.by[n]
        require(n in cfg['enabled'] and s['qualification']!='blocked','Service disabled or awaiting security qualification: '+n)
        require(s['network']!='egress','Internet access not qualified');return s
    def ensure_net(self,s):
        if s['network']=='none':return 'none'
        n='net-'+s['network']
        if self.inspect(n,True) is None:self.e.run(['network','create','--internal',*self.labels(n),self.name(n)])
        return self.name(n)
    def flags(self,s,net):
        return ['--network',net,'--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=256','--memory',str(s['memory_mb'])+'m','--cpus',str(s['cpus']),'--pull=never','--log-driver=none','--read-only','--tmpfs','/tmp:rw,nosuid,nodev,size=512m']
    def running_memory(self):
        total=0
        for s in self.data['services']:
            if s['mode']=='job':continue
            obj=self.inspect(s['id'])
            if obj and obj.get('State',{}).get('Running'):total+=s['memory_mb']
        return total
    def budget(self,extra):
        require(self.running_memory()+extra<=self.data['profiles'][self.config()['profile']]['memory_mb'],'Resource budget exceeded; stop idle services or choose a larger profile')
    def start(self,n,verify=True):
        s=self.allowed(n); require(s['mode']!='job','Service is per-job, not resident'); self.e.check()
        # Validate all images before mutation.
        ref=self.image(n)
        if s['health']['kind']!='valkey':self.image('probe')
        for dep in s['requires']:self.start(dep,verify=verify)
        obj=self.inspect(n)
        if obj:
            # Never silently change the image/config of an existing container.
            require(obj.get('Config',{}).get('Labels',{}).get('io.cos.image')==ref,'Image lock changed; controlled replacement required')
            if not obj.get('State',{}).get('Running'):
                self.budget(s['memory_mb']); self.e.run(['start',self.name(n)],timeout=120)
        else:
            self.budget(s['memory_mb']); net=self.ensure_net(s)
            args=['run','-d','--name',self.name(n),*self.labels(n),'--label','io.cos.image='+ref,*self.flags(s,net)]
            if net!='none':args+=['--network-alias',n]
            for k,v in s['environment'].items():args+=['--env',k+'='+v]
            for i,target in enumerate(s['volumes']):
                # Podman-managed named volume, intentionally not auto-removed. Migration/backup via service-native snapshot.
                vol=self.name(n+'-data-'+str(i)); rr=self.e.run(['volume','inspect',vol],allow_failure=True)
                if rr.returncode:
                    ex=self.e.run(['volume','exists',vol],allow_failure=True);require(ex.returncode==1,'Volume state unknown')
                    self.e.run(['volume','create',*self.labels(n),vol])
                else:
                    v=json.loads(rr.stdout)[0];require(v.get('Labels',{}).get('io.cos.instance')==self.config()['instance'] and v.get('Labels',{}).get('io.cos.service')==n,'Volume ownership conflict')
                args+=['--volume',vol+':'+target+':rw']
            if n=='opa':
                policy=safe_path(Path(__file__).parent/'policy.rego');args+=['--volume',str(policy)+':/etc/cos/policy.rego:ro']
            self.e.run([*args,ref,*s['command'],*(['/etc/cos/policy.rego'] if n=='opa' else [])],timeout=120)
        if verify:
            for attempt in range(10):
                if self.health(n):break
                time.sleep(2)
            else:raise ValueError('Service failed readiness: '+n)
        self.touch(n);return {'service':n,'state':'started','verified':verify}
    def touch(self,n):
        p=self.root/'runtime/service-access.json'; d=read_json(p,{})
        d[n]=time.time();write_json(p,d)
    def helper(self,s,request):
        ref=self.image('probe');self.budget(self.by['probe']['memory_mb'])
        require(s['network'] not in ('none','egress'),'Service not HTTP accessible')
        net=self.ensure_net(s); args=['run','--rm','-i','--name',self.name('job-'+uuid.uuid4().hex[:12]),*self.labels('job'),*self.flags(self.by['probe'],net),'--timeout=210',ref]
        return json.loads(self.e.run(args,data=json.dumps(request,allow_nan=False).encode(),timeout=180).stdout)
    def health(self,n):
        s=self.by[n]; obj=self.inspect(n)
        if not obj or not obj.get('State',{}).get('Running'):return False
        h=s['health']
        try:
            if h['kind']=='valkey':return self.valkey(['PING']).strip()==b'PONG'
            out=self.helper(s,{'host':n,'port':s['port'],'method':'GET','path':h.get('path','/'),'kind':h['kind'],'max_bytes':8192})
            return out.get('ok') is True
        except (ValueError,OSError,subprocess.SubprocessError,KeyError):return False
    def valkey(self,args,data=None):
        require(args and args[0] in ('PING','SETEX','GETDEL','DEL','TTL'),'Unsupported session operation')
        if args[0]!='PING': require(len(args)>1 and re.fullmatch(r'cos:lease:[a-f0-9]{32}',args[1]),'Invalid session key')
        self.allowed('valkey'); require(self.inspect('valkey') is not None,'Valkey not installed')
        cli=['exec','-i',self.name('valkey'),'valkey-cli','-s','/tmp/cos-valkey.sock','--raw']
        if data is not None:cli+=['-x']
        return self.e.run([*cli,*args],data=data).stdout
    def stop(self,n):
        require(n in self.by,'Unknown service'); obj=self.inspect(n)
        if obj and obj.get('State',{}).get('Running'):self.e.run(['stop','--time','10',self.name(n)],timeout=30)
        return {'service':n,'state':'stopped','volumes_retained':True}
    def job(self,n,request):
        s=self.allowed(n);require(s['mode']=='job' and s['network']=='none','Unsupported job network');self.e.check();self.budget(s['memory_mb'])
        ref=self.image(n); name=self.name('job-'+uuid.uuid4().hex[:12]); args=['run','--rm','-i','--name',name,*self.labels('job'),*self.flags(s,'none'),'--timeout=210',ref]
        try:
            if n=='ocrmypdf':
                raw=base64.b64decode(request['data_base64'],validate=True)
                out=self.e.run([*args,'--skip-text','-','-'],data=raw,timeout=180).stdout
                return {'ok':True,'body':base64.b64encode(out).decode()}
            return json.loads(self.e.run(args,data=json.dumps(request,allow_nan=False).encode(),timeout=180).stdout)
        except subprocess.TimeoutExpired:
            # The runner timeout can leave a container behind; stop only the exact owned job.
            obj=self.e.run(['container','inspect',name],allow_failure=True)
            if not obj.returncode:
                labels=json.loads(obj.stdout)[0].get('Config',{}).get('Labels',{})
                if labels.get('io.cos.instance')==self.config()['instance'] and labels.get('io.cos.service')=='job':self.e.run(['stop','--time','5',name],timeout=15,allow_failure=True)
            raise ValueError('Job timed out; inspect owned job state') from None
    def tick(self,boot=False):
        self.e.check(); cfg=self.config(); events=[]; access=read_json(self.root/'runtime/service-access.json',{}); attempts=read_json(self.root/'runtime/service-repairs.json',{})
        for n in reversed(validate(self.data)):
            s=self.by[n]
            if n not in cfg['enabled'] or s['mode']=='job':continue
            try:
                obj=self.inspect(n); running=obj and obj.get('State',{}).get('Running')
                if s['mode']=='demand' and running and time.time()-access.get(n,0)>s['idle_minutes']*60:
                    # Don't stop a dependency while its consumer runs.
                    if any(n in x['requires'] and (self.inspect(x['id']) or {}).get('State',{}).get('Running') for x in self.data['services']):continue
                    events.append(self.stop(n));continue
                if s['mode']=='boot':
                    if running and self.health(n):attempts[n]=0;continue
                    if attempts.get(n,0)>=2:events.append({'service':n,'state':'escalated'});continue
                    attempts[n]=attempts.get(n,0)+1;write_json(self.root/'runtime/service-repairs.json',attempts)
                    if running:self.stop(n)
                    events.append(self.start(n));attempts[n]=0
            except (ValueError,OSError,subprocess.SubprocessError) as e:events.append({'service':n,'state':'blocked','reason':str(e)[:250]})
        write_json(self.root/'runtime/service-repairs.json',attempts);return events
