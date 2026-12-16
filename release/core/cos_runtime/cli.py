"""Local operator CLI. Administrative actions are not MCP tools."""
import argparse,getpass,hashlib,json,os,platform,shlex,shutil,subprocess,sys
from pathlib import Path
from .util import require,mutex,read_json,write_json,atomic,safe_path
from .capabilities import check,change,report
from .controller import Controller
from .gateway import Gateway
from .credentials import Vault,ValkeyCache

def operator(prompt):
    require(sys.stdin.isatty() and sys.stderr.isatty(),'Trusted interactive local terminal required')
    require(input(prompt+' Type YES to confirm: ')=='YES','Operation cancelled')

def password(prompt='Vault passphrase: '):
    require(sys.stdin.isatty() and sys.stderr.isatty(),'Use a trusted local terminal; never send credentials to an AI')
    return getpass.getpass(prompt)

def prerequisites():
    import platform
    if shutil.which('podman'):return {'podman':shutil.which('podman'),'action':'Verify rootless and local engine before starting services'}
    if platform.system()!='Linux':return {'podman':None,'action':'Install official Podman and qualify Podman Machine separately; not supported in this release candidate'}
    for cmd in ('apt-get','dnf','zypper','pacman','apk'):
        if shutil.which(cmd):
            c={'apt-get':['sudo','apt-get','install','-y','podman'],'dnf':['sudo','dnf','install','-y','podman'],'zypper':['sudo','zypper','install','-y','podman'],'pacman':['sudo','pacman','-S','--needed','podman'],'apk':['sudo','apk','add','podman']}[cmd]
            return {'podman':None,'command':c,'package_manager':cmd,'action':'User-approved package manager installation; no automatic escalation'}
    return {'podman':None,'action':'Install Podman using your approved distribution package manager'}

def configure_login(root):
    require(platform.system()=='Linux' and shutil.which('systemctl'),'systemd user services required')
    root=Path(root).absolute(); launcher=root/'bin/cos-kit.py'; require(launcher.is_file(),'Stable launcher not installed')
    operator('Enable COS user timer at login (not system-wide boot)')
    # systemd quoting: percent escape, literal double quotes, no shell.
    def q(s):return '"'+str(s).replace('\\','\\\\').replace('"','\\"').replace('%','%%').replace('$','$$')+'"'
    dest=Path.home()/'.config/systemd/user';dest.mkdir(parents=True,exist_ok=True)
    unit='[Unit]\nDescription=COS Tool Runtime reconciliation\n[Service]\nType=oneshot\nUMask=0077\nExecStart='+q(sys.executable)+' '+q(launcher)+' tool tick\nTimeoutStartSec=600\n'
    timer='[Unit]\nDescription=COS bounded service reconciliation\n[Timer]\nOnStartupSec=45s\nOnUnitInactiveSec=5min\nPersistent=false\n[Install]\nWantedBy=timers.target\n'
    for name,body in [('cos-kit-tools.service',unit),('cos-kit-tools.timer',timer)]:
        p=safe_path(dest/name)
        if p.exists():require(p.read_text()==body,'Existing user unit differs; preserve and review manually')
        else:
            # Do not change permissions of the user's whole systemd config directory.
            fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,'w') as f:f.write(body);f.flush();os.fsync(f.fileno())
    subprocess.run(['systemctl','--user','daemon-reload'],check=True);subprocess.run(['systemctl','--user','enable','--now','cos-kit-tools.timer'],check=True)
    return {'login_timer':'enabled','boot_before_login':'Requires explicit administrator-configured user lingering; not modified'}

def tool(root,argv):
    p=argparse.ArgumentParser(prog='cos-kit tool');sub=p.add_subparsers(dest='cmd',required=True)
    for c in ('list','plan','prerequisites','install-podman','status','tick','login','boot'):sub.add_parser(c)
    q=sub.add_parser('configure');q.add_argument('profile',choices=['light','professional','advanced'])
    q=sub.add_parser('lock');q.add_argument('file',type=Path)
    for c in ('start','stop','pull','retry'):
        q=sub.add_parser(c);q.add_argument('service')
    q=sub.add_parser('restic');q.add_argument('snapshot',type=Path);q.add_argument('repository',type=Path);q.add_argument('--init',action='store_true')
    q=sub.add_parser('notebook');q.add_argument('path',type=Path);q.add_argument('sha256')
    q=sub.add_parser('invoke');q.add_argument('operation')
    q=sub.add_parser('review');q.add_argument('id')
    q=sub.add_parser('release');q.add_argument('id');q.add_argument('sha256')
    a=p.parse_args(argv); ctl=Controller(root)
    if a.cmd=='list':return ctl.data
    if a.cmd=='prerequisites':return prerequisites()
    if a.cmd=='install-podman':
        d=prerequisites();require('command' in d,'No supported package installation plan; inspect prerequisites');operator('Install Podman through '+shlex.join(d['command']));subprocess.run(d['command'],check=True);return prerequisites()
    if a.cmd=='plan':return {'profiles':ctl.data['profiles'],'services':[{'id':s['id'],'qualification':s['qualification'],'mode':s['mode'],'requires':s['requires']} for s in ctl.data['services']],'changes':False}
    if a.cmd=='restic':
        from .operator_jobs import restic_snapshot
        operator('Back up selected verified snapshot to '+str(a.repository));return restic_snapshot(root,a.snapshot,a.repository,password('Restic repository passphrase: '),a.init,ctl)
    if a.cmd=='notebook':
        from .operator_jobs import notebook_job
        operator('Execute reviewed notebook offline, digest '+a.sha256);return notebook_job(root,a.path,a.sha256,ctl)
    if a.cmd=='invoke':
        raw=sys.stdin.buffer.read(12*1024*1024+1);require(len(raw)<=12*1024*1024,'Input too large');return Gateway(root,ctl).invoke(a.operation,json.loads(raw))
    if a.cmd in ('review','release'):
        import re
        require(re.fullmatch('[a-f0-9]{32}',a.id),'Invalid result ID');p=Path(root)/'quarantine/tool-results'/a.id; receipt=read_json(p.with_suffix('.receipt.json'));require(receipt and receipt.get('id')==a.id,'Unknown result')
        source=safe_path(Path(receipt['file']));require(source.parent==p.parent and source.stem==a.id and source.is_file(),'Invalid result path');require(source.stat().st_size<=16*1024*1024,'Oversized result');raw=source.read_bytes();digest=hashlib.sha256(raw).hexdigest();require(digest==receipt['sha256'],'Candidate changed')
        operator('Inspect quarantined result in trusted local session')
        if a.cmd=='review':return receipt
        require(a.sha256==digest,'Approval payload digest mismatch');dest=Path(root)/'files/tool-output'/source.name;require(not dest.exists(),'Result already released');atomic(dest,raw);return {'released':str(dest),'sha256':digest,'note':'Operator-approved local release only; no external transmission'}
    if a.cmd not in ('stop','status','tick'):check(root,'tools')
    if a.cmd=='login':return configure_login(root)
    with mutex(Path(root),'tool-runtime.lock'):
        if a.cmd=='configure':return ctl.configure(a.profile)
        if a.cmd=='lock':operator('Register independently reviewed image digest lock');return ctl.install_lock(a.file)
        if a.cmd=='pull':
            ctl.allowed(a.service);ref=ctl.image(a.service);require(ctl.by[a.service]['image_kind']=='registry','Build local worker offline using reviewed recipe');operator('Pull exact approved image '+ref);ctl.e.check();ctl.e.run(['pull',ref],timeout=600);return {'image':ref,'qualification':'Live tests still required'}
        if a.cmd=='start':return ctl.start(a.service)
        if a.cmd=='stop':ctl.e.check();return ctl.stop(a.service)
        if a.cmd=='retry':
            ctl.allowed(a.service);operator('Reset bounded repair budget');p=Path(root)/'runtime/service-repairs.json';d=read_json(p,{});d[a.service]=0;write_json(p,d);return {'reset':a.service}
        if a.cmd=='status':
            ctl.e.check();return [{'id':s['id'],'running':bool((ctl.inspect(s['id']) or {}).get('State',{}).get('Running')) if s['mode']!='job' else None,'qualification':s['qualification']} for s in ctl.data['services']]
        if a.cmd in ('tick','boot'):
            # If tools deactivated, do not reactivate any service. Operator can stop existing services.
            check(root,'tools');return ctl.tick(a.cmd=='boot')
    raise ValueError('Unknown tool command')

def credential(root,argv):
    p=argparse.ArgumentParser(prog='cos-kit credential');sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('init');sub.add_parser('list');q=sub.add_parser('add');q.add_argument('provider');q.add_argument('origin');q.add_argument('kind',choices=['password','api-token','refresh-token','browser-session']);q.add_argument('--account',default='');q=sub.add_parser('revoke');q.add_argument('id');q=sub.add_parser('lease');q.add_argument('id');q.add_argument('origin');q.add_argument('purpose');q.add_argument('--ttl',type=int,default=120);a=p.parse_args(argv)
    v=Vault(root)
    if a.cmd=='list':return v.list()
    if a.cmd!='revoke':check(root,'credentials')
    if a.cmd=='init':
        operator('Create encrypted credential vault');secret=password();require(secret==password('Confirm passphrase: '),'Passphrases differ');v.initialise(secret);return {'created':True,'note':'Keep passphrase separately; recovery cannot reconstruct it'}
    if a.cmd=='add':
        operator('Save credential for '+a.origin+' (no AI visibility)');pw=password();secret=password('Enter provider credential (hidden): ');return v.put(pw,a.provider,a.origin,a.kind,secret,a.account)
    if a.cmd=='revoke':operator('Revoke local credential and contact provider for remote revocation');return v.revoke(password(),a.id)
    if a.cmd=='lease':
        check(root,'tools')
        operator('Approve one-use credential lease for '+a.origin+' purpose '+a.purpose);pw=password();ctl=Controller(root)
        with mutex(Path(root),'tool-runtime.lock'):
            ctl.start('valkey');return v.issue(pw,a.id,a.origin,a.purpose,ValkeyCache(ctl),a.ttl)
    raise ValueError('Unknown credential operation')

def capability(root,argv):
    p=argparse.ArgumentParser(prog='cos-kit capability');p.add_argument('action',choices=['list','enable','disable']);p.add_argument('name',nargs='?');a=p.parse_args(argv)
    if a.action=='list':return report(root)
    operator(a.action+' protected business capability '+str(a.name)+' (data retained)');return change(root,a.name,a.action=='enable')
