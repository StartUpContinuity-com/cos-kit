import base64, datetime as dt, json, os, pathlib, shutil, sqlite3, subprocess, sys, tempfile, unittest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
BASE=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(BASE)); import install as i
class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='cos user '); self.addCleanup(self.tmp.cleanup)
        self.home=pathlib.Path(self.tmp.name)/'home'; self.home.mkdir(); self.root=self.home/'.local/cos-kit'
        self.private=Ed25519PrivateKey.generate(); self.key=pathlib.Path(self.tmp.name)/'public.pem'; self.key.write_bytes(self.private.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
        self.bundle=self.package('1.1.0',11)
    def package(self,v,seq):
        d=pathlib.Path(self.tmp.name)/('bundle-'+v); d.mkdir(); shutil.copytree(BASE/'release',d/'release'); shutil.copyfile(BASE/'install.py',d/'install.py')
        p=d/'release/core/cos.py'; p.write_text(p.read_text().replace("VERSION='2.41.0'",f"VERSION='{v}'"))
        m={'protocol':1,'schema':1,'version':v,'sequence':seq,'expires':(dt.date.today()+dt.timedelta(days=30)).isoformat(),'files':i.tree(d/'release'),'installer_sha256':i.sha(d/'install.py')}; i.js(d/'release-manifest.json',m); (d/'release.sig').write_text(base64.b64encode(self.private.sign(i.canonical(m))).decode()); return d
    def run_cmd(self,*args,ok=True):
        r=subprocess.run([sys.executable,*map(str,args)],capture_output=True,text=True,timeout=30,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        if ok: self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        else: self.assertNotEqual(r.returncode,0,r.stdout+r.stderr)
        return r
    def ins(self,*args,bundle=None,ok=True): return self.run_cmd(BASE/'install.py',*args,'--user-home',self.home,'--bundle',bundle or self.bundle,ok=ok)
    def cli(self,*args,ok=True): return self.run_cmd(self.root/'bin/cos-kit.py',*args,ok=ok)
    def init(self): self.ins('install','--harness','all','--public-key',self.key)
    def state(self): return json.loads((self.root/'active.json').read_text())
    def custom(self,body='First'):
        p=pathlib.Path(self.tmp.name)/'customer-skill'; p.mkdir(exist_ok=True); (p/'SKILL.md').write_text('---\nname: customer-skill\ndescription: Customer knowledge workflow.\n---\n'+body); (p/'reference.txt').write_text('important reference'); (p/'never-run.sh').write_text('exit 127\n'); return p
    def test_plan_no_writes(self):
        self.ins('plan','--harness','all'); self.assertFalse(self.root.exists())
    def test_signed_install_all_and_portable_skill(self):
        self.init(); self.assertEqual(self.state()['trust'],'signed'); self.assertEqual(len(self.state()['skills']),12)
        p=self.custom(); self.cli('kit','skill','add','--source',p); self.assertFalse(self.state()['skills']['customer-skill']['enabled']); self.cli('kit','skill','read','customer-skill',ok=False)
        self.cli('kit','skill','enable','customer-skill'); data=json.loads(self.cli('kit','skill','read','customer-skill').stdout); self.assertIn('First',data['instructions']); self.assertTrue(pathlib.Path(data['resource_directory']).is_relative_to(self.root))
        for loc in i.paths(self.home).values():
            stub=(loc/'customer-skill/SKILL.md').read_text(); self.assertIn('kit skill read customer-skill',stub); self.assertNotIn('First',stub)
        self.cli('kit','detach','--harness','claude'); self.assertFalse((self.home/'.claude/skills/customer-skill/SKILL.md').exists()); self.cli('kit','attach','--harness','claude'); self.assertTrue((self.home/'.claude/skills/customer-skill/SKILL.md').exists())
        self.cli('kit','skill','disable','customer-skill'); self.assertTrue(pathlib.Path(data['resource_directory']).exists()); self.assertFalse((self.home/'.agents/skills/customer-skill/SKILL.md').exists())
    def test_upgrade_rollback_data_survives_and_anti_replay(self):
        self.init(); w=json.loads(self.cli('add','workspace','{"name":"Keep me"}').stdout); self.cli('kit','skill','add','--source',self.custom(),'--enable'); (self.root/'files').mkdir(); (self.root/'files/client.txt').write_text('keep')
        newer=self.package('1.2.0',12); self.cli('kit','install','--bundle',newer,'--user-home',self.home); self.assertEqual(self.state()['version'],'1.2.0'); self.assertEqual(json.loads(self.cli('show','workspace',w['id']).stdout)['name'],'Keep me'); self.assertTrue(self.state()['skills']['customer-skill']['enabled']); self.assertEqual((self.root/'files/client.txt').read_text(),'keep'); self.assertTrue(list((self.root/'backups').glob('*.sqlite3')))
        w2=json.loads(self.cli('add','workspace','{"name":"Post update"}').stdout); self.cli('kit','rollback','--version','1.1.0'); self.assertEqual(self.state()['highwater'],12); self.assertEqual(json.loads(self.cli('show','workspace',w2['id']).stdout)['name'],'Post update'); self.ins('install',ok=False)
    def test_tamper_and_unsigned_rejected(self):
        (self.bundle/'release.sig').unlink(); self.ins('install','--harness','codex','--public-key',self.key,ok=False); self.ins('install','--harness','codex',ok=False); self.assertFalse((self.root/'active.json').exists())
    def test_payload_tamper_preserves_active(self):
        self.init(); b=self.package('1.2.0',12); (b/'release/core/GUIDE.md').write_text('corrupt'); self.ins('install',bundle=b,ok=False); self.assertEqual(self.state()['version'],'1.1.0')
    def test_repair_builtin_release_and_missing_adapter(self):
        self.init(); w=json.loads(self.cli('add','workspace','{"name":"Keep"}').stdout); path=self.root/'releases/1.1.0/core/GUIDE.md'; path.write_text('broken'); entry=self.state()['skills']['cos-start']; sk=i.skill_path(self.root,'cos-start',entry['digest'])/'SKILL.md'; sk.write_text('damaged'); stub=self.home/'.dsh/skills/cos-start/SKILL.md'; stub.unlink()
        self.cli('status',ok=False); self.cli('kit','repair'); self.assertTrue(stub.exists()); self.assertEqual(json.loads(self.cli('kit','doctor').stdout)['problems'],[]); self.assertEqual(json.loads(self.cli('show','workspace',w['id']).stdout)['name'],'Keep'); self.assertEqual(len(list((self.root/'quarantine').iterdir())),2)
    def test_repair_does_not_overwrite_edited_stub(self):
        self.init(); p=self.home/'.claude/skills/cos-start/SKILL.md'; p.write_text('user edited'); r=json.loads(self.cli('kit','repair').stdout); self.assertIn(str(p),r['adapters']['conflicts']); self.assertEqual(p.read_text(),'user edited')
    def test_snapshot_restore_new_home_and_no_overwrite(self):
        self.init(); w=json.loads(self.cli('add','workspace','{"name":"Portable"}').stdout); self.cli('kit','skill','add','--source',self.custom(),'--enable'); (self.root/'files').mkdir(); (self.root/'files/client.txt').write_text('client data'); snap=json.loads(self.cli('kit','snapshot').stdout)['snapshot']
        new=self.home.parent/'new home'; new.mkdir(); self.run_cmd(BASE/'install.py','install','--bundle',self.bundle,'--user-home',new,'--harness','codex','--public-key',self.key); launcher=new/'.local/cos-kit/bin/cos-kit.py'; self.run_cmd(launcher,'kit','restore','--source',snap,'--confirm-restore'); self.assertEqual(json.loads(self.run_cmd(launcher,'show','workspace',w['id']).stdout)['name'],'Portable'); self.assertEqual((new/'.local/cos-kit/files/client.txt').read_text(),'client data'); self.assertFalse(json.loads((new/'.local/cos-kit/active.json').read_text())['skills']['customer-skill']['enabled']); self.run_cmd(launcher,'add','workspace','{"name":"New data"}'); self.run_cmd(launcher,'kit','restore','--source',snap,'--confirm-restore',ok=False)
    def test_skill_version_and_symlink_reject(self):
        self.init(); self.cli('kit','skill','add','--source',self.custom(),'--enable'); digest=self.state()['skills']['customer-skill']['digest']; self.cli('kit','skill','add','--source',self.custom('Second'),ok=False); self.cli('kit','skill','add','--source',self.custom('Second'),'--replace','--enable'); self.cli('kit','skill','restore-version','customer-skill','--digest',digest); self.cli('kit','skill','read','customer-skill',ok=False); self.cli('kit','skill','enable','customer-skill'); self.assertIn('First',json.loads(self.cli('kit','skill','read','customer-skill').stdout)['instructions']); (self.custom()/'link').symlink_to(self.key); self.cli('kit','skill','add','--source',self.custom(),'--replace',ok=False)
    def test_busy_lock_blocks_update(self):
        self.init(); import fcntl
        with (self.root/'lifecycle.lock').open('r+') as f:
            fcntl.flock(f,fcntl.LOCK_SH); self.ins('install',bundle=self.package('1.2.0',12),ok=False)
        self.assertEqual(self.state()['version'],'1.1.0')
    def test_newer_schema_blocks_upgrade(self):
        self.init(); self.cli('status'); c=sqlite3.connect(self.root/'data/cos.sqlite3'); c.execute('PRAGMA user_version=99'); c.close(); self.ins('install',bundle=self.package('1.2.0',12),ok=False); self.assertEqual(self.state()['version'],'1.1.0')
    def test_adopt_r1_with_data(self):
        old=BASE/'reference/legacy-r1/install.py'
        if not old.exists(): self.skipTest('Extract original reference archive to reference/legacy-r1')
        self.run_cmd(old,'install','--user-home',self.home,'--harness','claude'); w=json.loads(self.cli('add','workspace','{"name":"Legacy"}').stdout); self.ins('install','--harness','codex','--public-key',self.key,ok=False); self.ins('install','--harness','codex','--public-key',self.key,'--adopt-r1'); self.assertEqual(json.loads(self.cli('show','workspace',w['id']).stdout)['name'],'Legacy'); self.assertEqual(set(self.state()['hosts']),{'claude','codex'}); self.assertFalse((self.root/'install-manifest.json').exists())
    def test_bootstrap_recovery(self):
        self.init(); p=self.root/'bin/cos-kit.py'; p.write_text('corrupt'); self.ins('repair',ok=False); self.ins('repair','--recover-bootstrap'); self.cli('status')
    def test_journal_recovery(self):
        self.init(); p=self.home/'.claude/skills/cos-start/SKILL.md'; h=i.sha(p); ledger=self.root/'config/adapter-ledger.json'; data=json.loads(ledger.read_text()); data[str(p)]['hashes'].append('0'*64); i.js(ledger,data); p.unlink(); self.cli('kit','repair'); self.assertEqual(i.sha(p),h)
if __name__=='__main__': unittest.main(verbosity=2)
