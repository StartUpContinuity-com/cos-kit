#!/usr/bin/env python3
"""Test an actual R2.30 unsigned-to-2.40.0 upgrade in a temporary home using extracted prior bundle."""
import argparse,json,os,pathlib,subprocess,sys,tempfile
BASE=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('prior',type=pathlib.Path,help='Extracted R2.30 folder');a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='cos-upgrade-review-') as t:
    home=pathlib.Path(t)/'home';home.mkdir();root=home/'.local/cos-kit';launcher=root/'bin/cos-kit.py'
    def call(path,*args):
        r=subprocess.run([sys.executable,str(path),*map(str,args)],check=True,capture_output=True,text=True,timeout=60,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'});return r.stdout
    call(a.prior/'install.py','install','--user-home',home,'--harness','codex','--development-unsigned')
    w=json.loads(call(launcher,'add','workspace','{"name":"Upgrade test"}'));(root/'files').mkdir();(root/'files/client.txt').write_text('synthetic preserved file')
    call(launcher,'tool','configure','light')
    call(BASE/'setup.py','--user-home',home,'--harness','codex','--development-unsigned','--recover-bootstrap')
    assert json.loads(call(launcher,'status'))['version']=='2.40.0'
    assert json.loads(call(launcher,'show','workspace',w['id']))['name']=='Upgrade test'
    assert (root/'files/client.txt').read_text()=='synthetic preserved file'
    assert json.loads((root/'config/tool-runtime.json').read_text())['profile']=='light'
    assert not json.loads(call(launcher,'kit','doctor'))['problems']
    print('PASS: actual unsigned R2.30 -> R2.40 upgrade, workspace, client file, resource profile and doctor.')
