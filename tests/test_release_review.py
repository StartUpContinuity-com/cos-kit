"""R2.40 regression checks for final review fixes; no real customer data."""
import contextlib,io,json,os,pathlib,subprocess,sys,tempfile,unittest
from unittest.mock import Mock
BASE=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'release/core'));sys.path.insert(0,str(BASE))
import cos,install
from cos_runtime import capabilities
from cos_runtime.credentials import Vault
from cos_runtime.gateway import request_for
from cos_runtime.catalogue import load
from cos_runtime.images.worker import office

class Review(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=pathlib.Path(self.tmp.name);self.root=self.base/'home/.local/cos-kit'
    def run_cmd(self,*args,ok=True,env=None):
        r=subprocess.run([sys.executable,*map(str,args)],capture_output=True,text=True,timeout=40,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1',**(env or {})})
        self.assertEqual(r.returncode==0,ok,r.stdout+r.stderr);return r
    def test_cli_readonly_does_not_create_db(self):
        self.run_cmd(BASE/'release/core/cos.py','list','workspace',ok=False,env={'COS_KIT_HOME':str(self.root)})
        self.assertFalse((self.root/'data/cos.sqlite3').exists())
    def test_credential_disable_blocks_existing_lease(self):
        v=Vault(self.root);pw='synthetic passphrase 123';v.initialise(pw);m=v.put(pw,'crm','https://example.com','api-token','test-token');cache=Mock();h=v.issue(pw,m['id'],m['origin'],'read',cache);capabilities.change(self.root,'credentials',False)
        with self.assertRaises(ValueError):v.consume_for_connector(pw,h['lease'],m['origin'],'read',cache,lambda s:self.fail('secret exposed'))
        cache.getdel.assert_not_called()
    def test_presentation_preserves_every_row(self):
        import base64
        from pptx import Presentation
        rows=[[f'Row {i:03}'] for i in range(23)]
        r=office({'format':'pptx','title':'Review','rows':rows});p=Presentation(io.BytesIO(base64.b64decode(r['body'])))
        result='\n'.join(s.placeholders[1].text for s in p.slides)
        self.assertEqual(len(p.slides),5)
        for row in rows:self.assertIn(row[0],result)
        op=next(x for x in load()['operations'] if x['handler']=='office')
        with self.assertRaises(ValueError):request_for(op,{'format':'pptx','title':'Review','rows':[['x'*181]]})
    def test_portable_disabled_capabilities_and_diagnostic(self):
        home=self.root.parent.parent;home.mkdir(parents=True);self.run_cmd(BASE/'setup.py','--user-home',home,'--harness','all','--profile','light','--development-unsigned')
        launcher=self.root/'bin/cos-kit.py';w=json.loads(self.run_cmd(launcher,'add','workspace','{"name":"Portable review"}').stdout)
        capabilities.change(self.root,'strategy',False);self.run_cmd(launcher,'kit','skill','disable','cos-ogsm');snapshot=json.loads(self.run_cmd(launcher,'kit','snapshot').stdout)['snapshot']
        other=self.base/'other';other.mkdir();self.run_cmd(BASE/'setup.py','--user-home',other,'--harness','codex','--development-unsigned');dest=other/'.local/cos-kit';cli=dest/'bin/cos-kit.py'
        self.run_cmd(cli,'kit','restore','--source',snapshot,'--confirm-restore');self.assertIn('strategy',capabilities.state(dest)['disabled']);self.assertFalse(json.loads((dest/'active.json').read_text())['skills']['cos-ogsm']['enabled']);self.assertEqual(json.loads(self.run_cmd(cli,'show','workspace',w['id']).stdout)['name'],'Portable review')
        (dest/'active.json').write_text('{broken');r=json.loads(self.run_cmd(BASE/'install.py','doctor','--user-home',other).stdout);self.assertEqual(r['status'],'recovery-required');self.assertTrue(r['committed_candidates']);self.assertEqual((dest/'active.json').read_text(),'{broken')
    def test_detect_desktop_generic(self):
        # Hermetic: isolate from the host machine's system-wide desktop directories.
        saved=(install.DESKTOP_ENTRY_DIRS,install.SYSTEM_DESKTOP_DIRS)
        install.DESKTOP_ENTRY_DIRS=('.local/share/applications',); install.SYSTEM_DESKTOP_DIRS=()
        try:
            home=self.base/'detection-home';d=home/'.local/share/applications';d.mkdir(parents=True)
            (d/'chatgpt.desktop').write_text('[Desktop Entry]\nName=ChatGPT\nExec=/usr/bin/chatgpt\n')
            (d/'helper.desktop').write_text('[Desktop Entry]\nName=SuperHelper AI Assistant\nExec=/opt/helper\n')
            (d/'calculator.desktop').write_text('[Desktop Entry]\nName=Calculator\nExec=calc\n')
            r=install.detect_desktop(home)
            self.assertIn('chatgpt',r['apps']);self.assertTrue(r['apps']['chatgpt']['desktop_entries'])
            found=[p['entry'] for p in r['possible_ai_apps']]
            self.assertIn('helper.desktop',found);self.assertNotIn('calculator.desktop',found);self.assertNotIn('chatgpt.desktop',found)
            self.assertEqual(install.detect_desktop(self.base/'missing-home'),{'apps':{},'possible_ai_apps':[],'scanned_dirs':0})
        finally:
            install.DESKTOP_ENTRY_DIRS,install.SYSTEM_DESKTOP_DIRS=saved
        # The shipped defaults must include system-wide directories so catalogue apps
        # installed system-wide are still found on any machine.
        self.assertIn('/usr/share/applications',install.SYSTEM_DESKTOP_DIRS)

if __name__=='__main__':unittest.main()
