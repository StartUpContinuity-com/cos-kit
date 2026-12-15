import contextlib, datetime as dt, importlib.util, json, os, pathlib, sqlite3, subprocess, sys, tempfile, unittest
BASE=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'release/core')); import cos

class Core(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=pathlib.Path(self.tmp.name)
        self.c=cos.connect(self.root); self.addCleanup(self.c.close)
        self.w=cos.add(self.c,'workspace',{'name':'Synthetic enterprise'})
        self.child=cos.add(self.c,'workspace',{'name':'Sales','parent_id':self.w['id']})
        self.o=cos.add(self.c,'objective',{'workspace_id':self.w['id'],'title':'Increase revenue','owner':'Executive','horizon':'FY2027'})
    def s(self,**extra):
        data={'objective_id':self.o['id'],'title':'Improve conversion','description':'Synthetic plan','complexity':2,'months':3,'cost_gbp':100000,'fte_months':12,'skills_fit':4,'contribution':5,'skills':['CRM analysis'],'rationale':'Synthetic evidence'}; data.update(extra)
        return cos.add(self.c,'strategy',data)
    def m(self,**extra):
        p={'objective_id':self.o['id'],'name':'Revenue','target':100,'direction':'higher','unit':'GBP','source':'Manual test','max_age_hours':24}; p.update(extra)
        return cos.add(self.c,'metric',p)
    def obs(self,m,val,when=None): return cos.add(self.c,'observation',{'metric_id':m['id'],'value':val,'observed_at':when or cos.now(),'source_ref':'test fixture'})
    def test_workspaces_context(self):
        ctx=cos.context(self.c,self.child['id']); self.assertEqual(ctx['ancestors'][0]['id'],self.w['id']); self.assertEqual(ctx['objectives'],[])
    def test_goal_discussion_strategy(self):
        g=cos.add(self.c,'goal',{'objective_id':self.o['id'],'name':'Revenue','baseline':80,'target':100,'unit':'GBP','direction':'higher','due':'2027-12-31'})
        d=cos.add(self.c,'discussion',{'objective_id':self.o['id'],'author':'Test user','text':'Improve conversion'}); s=self.s(discussion_id=d['id']); self.assertEqual(s['discussion_id'],d['id']); self.assertEqual(cos.context(self.c,self.w['id'])['goals'][0]['id'],g['id'])
    def test_ranking_math_and_ties(self):
        a=self.s(); b=self.s(title='Same score'); self.s(title='Lower score',contribution=1)
        ranked=cos.rank(self.c,self.o['id'])['ranking']; self.assertEqual(ranked[0]['score'],round(30+15*.75+15*.75+15*.8+10*.9+15*.75,4)); self.assertEqual([r['rank'] for r in ranked],[1,1,3]); self.assertEqual({ranked[0]['id'],ranked[1]['id']},{a['id'],b['id']}); self.assertEqual(ranked[0]['criterion_ranks']['contribution'],1)
    def test_invalid_values(self):
        for extra in ({'cost_gbp':-1},{'skills_fit':0},{'months':float('nan')},{'complexity':2.5},{'contribution':True}):
            with self.assertRaises(ValueError): self.s(**extra)
        self.assertEqual(cos.records(self.c,'strategy'),[])
        with self.assertRaises(ValueError): cos.rank(self.c,self.o['id'],{k:0 for k in cos.WEIGHTS})
    def test_cross_objective_discussion(self):
        other=cos.add(self.c,'objective',{'workspace_id':self.child['id'],'title':'Other','owner':'Sales','horizon':'FY2027'}); d=cos.add(self.c,'discussion',{'objective_id':other['id'],'author':'x','text':'x'})
        with self.assertRaises(ValueError): self.s(discussion_id=d['id'])
    def test_cascade_and_duplicate(self):
        s=self.s(); a=cos.cascade(self.c,s['id'],self.child['id'],'Sales','2027','Selected after review'); b=cos.cascade(self.c,s['id'],self.child['id'],'Sales','2027','Repeated')
        self.assertFalse(a['already_cascaded']); self.assertTrue(b['already_cascaded']); self.assertEqual(a['objective']['id'],b['objective']['id']); self.assertEqual(a['objective']['parent_strategy_id'],s['id'])
        self.assertEqual(len(cos.records(self.c,'objective')),2)
    def test_invalid_cascade_transaction(self):
        s=self.s(); before=len(cos.records(self.c,'objective'))
        with self.assertRaises(ValueError): cos.cascade(self.c,s['id'],self.child['id'],'','2027','why')
        self.assertEqual(len(cos.records(self.c,'objective')),before)
    def test_cas_and_immutable_evidence(self):
        p=cos.add(self.c,'project',{'workspace_id':self.child['id'],'objective_id':self.o['id'],'title':'CRM project','owner':'Sales','status':'active','due':'2027-12-31','progress_pct':20}); updated=cos.update(self.c,'project',p['id'],1,{'progress_pct':50}); self.assertEqual(updated['version'],2)
        with self.assertRaises(ValueError): cos.update(self.c,'project',p['id'],1,{'progress_pct':80})
        s=self.s()
        with self.assertRaises(ValueError): cos.update(self.c,'strategy',s['id'],1,{'contribution':1})
    def test_monitor_unknown_stale_dedup(self):
        m=self.m(); self.assertEqual(cos.monitor(self.c)[0]['state'],'unknown'); old=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=2)).isoformat(); self.obs(m,80,old); self.assertEqual(cos.monitor(self.c)[0]['state'],'stale')
        ob=self.obs(m,80); a=cos.monitor(self.c)[0]; b=cos.monitor(self.c)[0]; self.assertEqual(a['state'],'off-target'); self.assertEqual(a['finding_id'],b['finding_id']); self.assertEqual(len(cos.records(self.c,'finding')),1)
        self.obs(m,101); self.assertEqual(cos.monitor(self.c)[0]['state'],'on-target'); self.assertEqual(len(cos.records(self.c,'finding')),1)
    def test_task_and_learning_limits(self):
        p={'workspace_id':self.w['id'],'objective_id':self.o['id'],'title':'Test','deliverable':'Report','acceptance':['Reconcile totals'],'allowed_actions':['read'],'max_repairs':3,'max_cost_gbp':2}
        self.assertEqual(cos.add(self.c,'task_contract',p)['max_repairs'],3)
        with self.assertRaises(ValueError): cos.add(self.c,'task_contract',{**p,'max_repairs':4})
        with self.assertRaises(ValueError): cos.add(self.c,'learning',{'workspace_id':self.w['id'],'finding':'x','evidence':'x','proposed_rule':'x','status':'approved'})
    def test_export_backup_restore(self):
        s=self.s(); path=pathlib.Path(cos.export(self.c,self.root)); self.assertEqual(json.loads((path/'strategy.json').read_text())[0]['id'],s['id']); self.assertEqual(len(list(path.glob('*.json'))),len(cos.FIELDS)+2)
        b=cos.backup(self.c,self.root); restored=self.root/'restore/data'; restored.mkdir(parents=True); import shutil; shutil.copyfile(b,restored/'cos.sqlite3')
        with contextlib.closing(cos.connect(restored.parent)) as r: self.assertEqual(cos.get(r,'strategy',s['id'])['title'],s['title']); self.assertEqual(r.execute('PRAGMA integrity_check').fetchone()[0],'ok')
    def test_refuse_newer_schema(self):
        c=sqlite3.connect(self.root/'data/cos.sqlite3'); c.execute('PRAGMA user_version=99'); c.close()
        with self.assertRaises(ValueError): cos.connect(self.root)


if __name__=="__main__": unittest.main()
