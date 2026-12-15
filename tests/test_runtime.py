import base64,contextlib,copy,io,json,os,sqlite3,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'release/core'))
from cos_runtime import catalogue,capabilities
from cos_runtime.controller import Controller
from cos_runtime.gateway import Gateway,request_for
from cos_runtime.credentials import Vault,ValkeyCache
from cos_runtime.util import write_json,canonical
import cos
class Cache:
    def __init__(self):self.data={}
    def setex(self,k,t,v):self.data[k]=(time.time()+t,v)
    def getdel(self,k):
        v=self.data.pop(k,None);return v[1] if v and v[0]>time.time() else None
class FakeEngine:
    def __init__(self):self.calls=[];self.objects={}
    def check(self):return True
    def run(self,args,data=None,timeout=60,allow_failure=False):
        from types import SimpleNamespace as R
        self.calls.append((args,data));
        if args[0] in ('network','container','volume') and args[1] in ('exists','inspect'):
            o=self.objects.get(args[-1]);return R(returncode=0 if o else 1,stdout=json.dumps([o]).encode() if o else b'')
        if args[:2]==['network','create']:
            name=args[-1]; labels=dict(a.split('=',1) for a in args if a.startswith('io.cos.'));self.objects[name]={'internal':True,'labels':labels};return R(returncode=0,stdout=b'')
        if args[0]=='run':
            if '--rm' in args:
                q=json.loads(data);return R(returncode=0,stdout=json.dumps({'ok':True,'body':base64.b64encode(b'{"result":true}').decode()}).encode())
            name=args[args.index('--name')+1];labels=dict(a.split('=',1) for a in args if a.startswith('io.cos.'));self.objects[name]={'Config':{'Labels':labels},'State':{'Running':True}};return R(returncode=0,stdout=b'')
        if args[0]=='exec':return R(returncode=0,stdout=b'PONG\n')
        if args[0] in ('start','stop'):
            self.objects[args[-1]]['State']['Running']=args[0]=='start';return R(returncode=0,stdout=b'')
        raise AssertionError(args)
class Runtime(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.engine=FakeEngine();self.ctl=Controller(self.root,self.engine);self.ctl.configure('professional')
    def lock(self):
        import platform
        write_json(self.ctl.lockpath,{'schema':1,'platform':'linux/'+{'x86_64':'amd64','aarch64':'arm64'}.get(platform.machine(),platform.machine()),'images':{s['id']:{'reference':('sha256:' if s['image_kind']=='local' else s['repository']+'@sha256:')+'a'*64,'qualification':'operator-approved'} for s in self.ctl.data['services']}})
    def test_manifest_and_generated_files(self):
        d=catalogue.load();self.assertEqual(len(d['services']),22);self.assertEqual(len({x['id'] for x in d['operations']}),len(d['operations']))
        for name,text in catalogue.generate(d).items():self.assertEqual((BASE/'generated'/name).read_text(),text)
    def test_manifest_cycle_and_network_denial(self):
        d=catalogue.load();d['services'][0]['requires']=['kroki'];self.assertRaises(ValueError,catalogue.validate,d)
        d=catalogue.load();next(s for s in d['services'] if s['id']=='playwright')['qualification']='candidate';self.assertRaises(ValueError,catalogue.validate,d)
    def test_no_image_no_start(self):
        self.assertRaises(ValueError,self.ctl.start,'valkey');self.assertFalse(any(x[0][0]=='run' for x in self.engine.calls))
    def test_rootless_private_valkey_command(self):
        self.lock();self.ctl.start('valkey');args=next(a for a,d in self.engine.calls if a[0]=='run');self.assertIn('--cap-drop=ALL',args);self.assertIn('--read-only',args);self.assertIn('--pull=never',args);self.assertEqual(args[args.index('--network')+1],'none');self.assertNotIn('-p',args);self.assertEqual(args[args.index('--port')+1],'0');self.assertIn('--appendonly',args)
        self.ctl.stop('valkey');self.assertFalse(self.engine.objects[self.ctl.name('valkey')]['State']['Running'])
    def test_foreign_container_never_touched(self):
        self.lock();self.engine.objects[self.ctl.name('valkey')]={'Config':{'Labels':{}},'State':{'Running':True}};self.assertRaises(ValueError,self.ctl.stop,'valkey');self.assertFalse(any(a[0]=='stop' for a,d in self.engine.calls))
    def test_blocked_service_and_egress(self):
        self.lock();self.assertRaises(ValueError,self.ctl.start,'searxng');self.assertRaises(ValueError,Gateway(self.root,self.ctl).invoke,'browser.interact',{});self.assertFalse(any(a[0]=='run' for a,d in self.engine.calls))
    def test_mutable_image_rejected(self):
        self.lock();d=json.loads(self.ctl.lockpath.read_text());d['images']['valkey']['reference']='docker.io/valkey/valkey:latest';write_json(self.ctl.lockpath,d);self.assertRaises(ValueError,self.ctl.start,'valkey')
    def test_capability_disable_cascade_and_reactivate(self):
        capabilities.change(self.root,'workspaces',False);r={x['id']:x for x in capabilities.report(self.root)};self.assertFalse(r['strategy']['effective']);self.assertFalse(r['god']['effective']);self.assertTrue(r['strategy']['protected']);self.assertRaises(ValueError,capabilities.check,self.root,'tools');capabilities.change(self.root,'workspaces',True);self.assertTrue(all(x['effective'] for x in capabilities.report(self.root)))
    def test_strict_tool_contracts(self):
        ops={x['id']:x for x in self.ctl.data['operations']};self.assertRaises(ValueError,request_for,ops['diagram.render'],{'type':'mermaid','format':'svg','source':'foo'});self.assertRaises(ValueError,request_for,ops['analytics.summary'],{'values':[True]});self.assertRaises(ValueError,request_for,ops['document.text'],{'format':'pdf','data_base64':'bad!'});self.assertRaises(ValueError,request_for,ops['model.list'],{'url':'https://evil.test'});r,ext=request_for(ops['diagram.render'],{'type':'mermaid','format':'png','source':'graph TD; A-->B'});self.assertEqual(r['path'],'/mermaid/png')
    def test_policy_fail_closed(self):
        self.lock();g=Gateway(self.root,self.ctl)
        with patch.object(self.ctl,'helper',return_value={'ok':False}):self.assertRaises(ValueError,g.invoke,'model.list',{})
        self.assertFalse((self.root/'quarantine/tool-results').exists())
    def test_gateway_quarantines_response(self):
        self.lock();g=Gateway(self.root,self.ctl);r=g.invoke('policy.health',{});self.assertEqual(r['state'],'quarantined');self.assertNotIn('file',r);self.assertEqual(len(list((self.root/'quarantine/tool-results').glob('*.json'))),2)
    def test_credential_cache_never_plaintext(self):
        v=Vault(self.root);pw='a safe passphrase 123';secret='SYNTHETIC_TEST_ONLY_secret';v.initialise(pw);meta=v.put(pw,'crm','https://crm.example.com','api-token',secret);c=Cache();h=v.issue(pw,meta['id'],meta['origin'],'crm.read',c,20)
        self.assertNotIn(secret,v.path.read_text());self.assertNotIn(pw,v.path.read_text());self.assertNotIn(secret,c.data[h['lease']][1].decode());self.assertNotIn(meta['id'],c.data[h['lease']][1].decode());self.assertNotIn(secret,json.dumps(v.list()));seen=[];res=v.consume_for_connector(pw,h['lease'],meta['origin'],'crm.read',c,lambda s:seen.append(s));self.assertEqual(seen,[secret]);self.assertNotIn(secret,json.dumps(res));self.assertRaises(ValueError,v.consume_for_connector,pw,h['lease'],meta['origin'],'crm.read',c,lambda s:None)
    def test_credentials_wrong_key_origin_expiry_revocation_tamper(self):
        v=Vault(self.root);pw='a safe passphrase 123';v.initialise(pw);m=v.put(pw,'crm','https://crm.example.com','password','synthetic');c=Cache();self.assertRaises(ValueError,v.issue,'wrong passphrase 123',m['id'],m['origin'],'crm.read',c);self.assertRaises(ValueError,v.issue,pw,m['id'],'https://evil.example.com','crm.read',c);self.assertRaises(ValueError,v.issue,pw,m['id'],m['origin'],'crm.read',c,301)
        h=v.issue(pw,m['id'],m['origin'],'crm.read',c);c.data[h['lease']]=(time.time()-1,c.data[h['lease']][1]);self.assertRaises(ValueError,v.consume_for_connector,pw,h['lease'],m['origin'],'crm.read',c,lambda s:None)
        h=v.issue(pw,m['id'],m['origin'],'crm.read',c);v.revoke(pw,m['id']);self.assertRaises(ValueError,v.consume_for_connector,pw,h['lease'],m['origin'],'crm.read',c,lambda s:None)
        obj=json.loads(v.path.read_text());obj['check']['ciphertext']=base64.b64encode(b'bad').decode();write_json(v.path,obj);self.assertRaises(ValueError,v.unlock,pw)
    def test_valkey_session_uses_stdin(self):
        self.lock();self.ctl.start('valkey');payload=b'ciphertext only';self.ctl.valkey(['SETEX','cos:lease:'+'a'*32,'120'],payload);args,stdin=self.engine.calls[-1];self.assertEqual(stdin,payload);self.assertNotIn(payload.decode(),args);self.assertIn('-x',args)
    def test_readonly_no_initialisation_and_schema_drift(self):
        self.assertRaises(ValueError,cos.connect_readonly,self.root);self.assertFalse((self.root/'data').exists());(self.root/'data').mkdir();p=self.root/'data/cos.sqlite3';c=sqlite3.connect(p);c.execute('PRAGMA user_version=1');c.close();self.assertRaises(ValueError,cos.connect,self.root)
    def test_multiple_breaches_same_incident(self):
        with contextlib.closing(cos.connect(self.root)) as c:
            w=cos.add(c,'workspace',{'name':'Demo'});o=cos.add(c,'objective',{'workspace_id':w['id'],'title':'Demo','owner':'User','horizon':'2027'});m=cos.add(c,'metric',{'objective_id':o['id'],'name':'Revenue','target':100,'direction':'higher','unit':'GBP','source':'Synthetic','max_age_hours':24})
            ids=[]
            for val in (60,70,80):
                cos.add(c,'observation',{'metric_id':m['id'],'value':val,'observed_at':cos.now(),'source_ref':'test'});ids.append(cos.monitor(c)[0]['finding_id'])
            self.assertEqual(len(set(ids)),1);self.assertEqual(len(cos.records(c,'finding')),1)
    def test_office_worker_local_generation(self):
        from cos_runtime.images.worker import office
        for fmt in ('docx','xlsx','pptx'):
            r=office({'format':fmt,'title':'Synthetic report','rows':[['=2+2','Test']]});self.assertTrue(base64.b64decode(r['body']).startswith(b'PK\x03\x04'))
if __name__=='__main__':unittest.main()
