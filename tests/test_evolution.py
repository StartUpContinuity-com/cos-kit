import sys,tempfile,unittest,json
from pathlib import Path
from contextlib import closing
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE/'release/core'))
import cos
from cos_runtime import knowledge as k,research as r,capabilities
from cos_runtime.util import write_json
class Evolution(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        with closing(cos.connect(self.root)) as c:
            self.a=cos.insert(c,'workspace',{'name':'Finance'})['id'];self.b=cos.insert(c,'workspace',{'name':'Sales'})['id']
    def propose(self):return k.propose(self.root,self.a,'lesson','Review credit notes before reconciliation','synthetic FIN-42')
    def test_memory_review_and_scope(self):
        m=self.propose();self.assertEqual(self.propose()['id'],m['id']);self.assertEqual(k.search(self.root,self.a)['records'],[])
        with self.assertRaises(ValueError):k.review(self.root,self.a,m['id'],'bad','approve')
        k.review(self.root,self.a,m['id'],m['digest'],'approve');self.assertEqual(len(k.search(self.root,self.a,'credit')['records']),1);self.assertEqual(k.search(self.root,self.b)['records'],[])
        k.review(self.root,self.a,m['id'],m['digest'],'revoke');self.assertEqual(k.search(self.root,self.a)['records'],[]);self.assertEqual(len(k.load(self.root,self.a)['records']),1)
    def test_memory_secret_and_scope_rejected(self):
        with self.assertRaises(ValueError):k.propose(self.root,self.a,'fact','password: synthetic_secret','fixture')
        with self.assertRaises(ValueError):k.propose(self.root,'../escape','fact','text','fixture')
        with self.assertRaises(ValueError):k.search(self.root,'does-not-exist')
    def test_memory_integrity(self):
        self.propose();s=k.load(self.root,self.a);s['records'][0]['content']['body']='changed';write_json(k.path(self.root,self.a),s)
        with self.assertRaises(ValueError):k.search(self.root,self.a)
    def test_everos_interchange_requires_review(self):
        f=self.root/'sample.json';write_json(f,{'schema':1,'origin':'everos-reviewed-export','kind':'fact','body':'Invoice controls require evidence','source':'reviewed sample','classification':'internal'});m=k.ingest_export(self.root,self.a,f);self.assertEqual(m['state'],'proposed');self.assertEqual(k.search(self.root,self.a)['records'],[])
    def test_research_selects_and_finalises(self):
        s=r.create(self.root,self.a,list(range(1,61)),'synthetic series',2);i=s['id'];self.assertNotIn('contract',s)
        r.trial(self.root,i,'mean3');s=r.trial(self.root,i,'trend3');self.assertEqual(s['best'],'trend3');self.assertEqual(s['best_score'],0)
        with self.assertRaises(ValueError):r.trial(self.root,i,'trend5')
        f=r.finalise(self.root,i);self.assertEqual(f['result']['candidate_holdout_mae'],0);self.assertEqual(f['result']['baseline_holdout_mae'],1);self.assertFalse(f['result']['production_promotion'])
        with self.assertRaises(ValueError):r.finalise(self.root,i)
    def test_research_rejects_arbitrary_code_and_tampering(self):
        s=r.create(self.root,self.a,list(range(30)),'fixture');i=s['id']
        with self.assertRaises(ValueError):r.trial(self.root,i,'exec arbitrary')
        r.trial(self.root,i,'trend3')
        with self.assertRaises(ValueError):r.trial(self.root,i,'trend3')
        s=r.read(self.root,i);s['contract']['budget']=99;write_json(r.file(self.root,i),s)
        with self.assertRaises(ValueError):r.trial(self.root,i,'mean3')
    def test_holdout_rejects_overfit_candidate(self):
        s=r.create(self.root,self.a,list(range(24))+[23]*6,'fixture');r.trial(self.root,s['id'],'trend3');f=r.finalise(self.root,s['id']);self.assertEqual(f['result']['verdict'],'retain-baseline')
    def test_disable_preserves_records(self):
        m=self.propose();capabilities.change(self.root,'memory',False)
        with self.assertRaises(ValueError):k.search(self.root,self.a)
        with self.assertRaises(ValueError):r.create(self.root,self.a,list(range(30)),'fixture')
        self.assertTrue(k.path(self.root,self.a).exists());capabilities.change(self.root,'memory',True);self.assertEqual(k.load(self.root,self.a)['records'][0]['id'],m['id'])
