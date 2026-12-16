#!/usr/bin/env python3
"""Run a synthetic end-to-end walkthrough in a NEW isolated home. No network/Podman/real harness writes."""
import argparse,json,os,pathlib,subprocess,sys,tempfile
BASE=pathlib.Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--home',type=pathlib.Path,help='New, nonexistent directory; omitted creates a retained temporary home');a=p.parse_args()
    if a.home:
        home=a.home.expanduser().absolute();home.mkdir(mode=0o700,parents=True,exist_ok=False)
    else:home=pathlib.Path(tempfile.mkdtemp(prefix='cos-test-drive-'))
    root=home/'.local/cos-kit'; env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}
    print('Isolated test home:',home,flush=True)
    def run(path,*args):
        r=subprocess.run([sys.executable,str(path),*map(str,args)],env=env,capture_output=True,text=True,timeout=60)
        if r.returncode:raise RuntimeError(r.stderr or r.stdout)
        return r.stdout
    run(BASE/'setup.py','--user-home',home,'--harness','all','--profile','light','--development-unsigned')
    cli=root/'bin/cos-kit.py'
    def call(*args):return json.loads(run(cli,*args))
    def add(kind,**data):return call('add',kind,json.dumps(data))
    assert call('status')['version']=='2.42.0'
    w=add('workspace',name='Synthetic enterprise');sales=add('workspace',name='Sales',parent_id=w['id']);o=add('objective',workspace_id=w['id'],title='Improve revenue',owner='Test manager',horizon='FY 2027')
    add('goal',objective_id=o['id'],name='Revenue',baseline=100,target=120,unit='GBP thousands',direction='higher',due='2027-12-31')
    d=add('discussion',objective_id=o['id'],author='Test team',text='Improve conversion and demand generation.')
    for title,contribution,cost in [('Improve conversion',5,12000),('Increase qualified leads',4,20000)]:
        add('strategy',objective_id=o['id'],title=title,description='Synthetic strategy',discussion_id=d['id'],complexity=2,months=3,cost_gbp=cost,fte_months=3,skills_fit=4,contribution=contribution,skills=['Sales analysis'],rationale='Synthetic comparison')
    ranked=call('rank',o['id']);strategy=ranked['ranking'][0]['id'];child=call('cascade',strategy,sales['id'],'--owner','Sales manager','--horizon','2027','--rationale','Synthetic selection')['objective']
    assert call('cascade',strategy,sales['id'],'--owner','Sales manager','--horizon','2027','--rationale','Repeat')['already_cascaded']
    m=add('metric',objective_id=o['id'],name='Revenue',target=120,direction='higher',unit='GBP thousands',source='Synthetic',max_age_hours=24)
    from datetime import datetime,timezone
    for val in (90,95):add('observation',metric_id=m['id'],value=val,observed_at=datetime.now(timezone.utc).isoformat(),source_ref='Synthetic')
    first=call('monitor')[0];assert call('monitor')[0]['finding_id']==first['finding_id'];add('decision',finding_id=first['finding_id'],owner='Test manager',rationale='Investigate synthetic variance',outcome='more-evidence')
    series=home/'series.json';series.write_text(json.dumps({'series':list(range(30)),'source':'Synthetic linear series'}));exp=call('research','create',w['id'],series,'--budget','2');call('research','trial',exp['id'],'mean3');call('research','trial',exp['id'],'trend3');final=call('research','finalise',exp['id']);assert final['result']['verdict']=='candidate-for-review'
    custom=home/'test-skill';custom.mkdir();(custom/'SKILL.md').write_text('---\nname: test-skill\ndescription: Synthetic portable test skill.\n---\nUse synthetic data only.\n');call('kit','skill','add','--source',custom,'--enable');assert call('kit','skill','read','test-skill')['name']=='test-skill'
    snapshot=call('kit','snapshot')['snapshot'];export=call('export')['export'];health=call('kit','doctor');assert not health['problems']
    result={'status':'PASS','home':str(home),'launcher':str(cli),'objective':o['id'],'child':child['id'],'finding':first['finding_id'],'research':final['result'],'snapshot':snapshot,'export':export,'protected_capabilities':len(call('capability','list')),'note':'Synthetic CLI walkthrough only; no real harness or containers invoked. Directory retained for review.'}
    (home/'test-drive-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
