"""Bounded experiment ledger and deterministic rolling forecast benchmark. No agent code execution."""
import math,uuid,statistics,datetime
from pathlib import Path
from .util import require,read_json,write_json,mutex
from .capabilities import check
from .knowledge import digest,scope,text

METHODS={'last','mean3','mean5','trend3','trend5'}
def score(series,start,end,method):
    errors=[]
    for i in range(start,end):
        if method=='last':pred=series[i-1]
        else:
            n=int(method[-1]);history=series[i-n:i]
            pred=statistics.mean(history) if method.startswith('mean') else history[-1]+(history[-1]-history[0])/(n-1)
        errors.append(abs(series[i]-pred))
    return statistics.mean(errors)
def file(root,id):
    require(isinstance(id,str) and len(id)==32 and all(c in '0123456789abcdef' for c in id),'Invalid experiment ID')
    return Path(root)/'data/research'/f'{id}.json'
def read(root,id):
    s=read_json(file(root,id));require(s is not None and s['schema']==1 and s['contract_hash']==digest(s['contract']),'Experiment missing or contract integrity mismatch');return s

def create(root,workspace,series,source,budget=4):
    check(root,'research');scope(root,workspace)
    require(isinstance(series,list) and 30<=len(series)<=10000 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e15 for v in series),'Use 30–10000 finite chronological observations')
    require(type(budget)==int and 1<=budget<=4,'Trial limit 1–4')
    n=len(series);contract={'workspace':workspace,'series':series,'source':text(source,1000),'metric':'rolling-one-step-MAE','baseline':'last','validation_start':int(n*.6),'holdout_start':int(n*.8),'budget':budget,'engine':'forecast-v1'}
    s={'schema':1,'id':uuid.uuid4().hex,'contract':contract,'contract_hash':digest(contract),'trials':[],'best':'last','best_score':score(series,contract['validation_start'],contract['holdout_start'],'last'),'status':'open','result':None}
    with mutex(Path(root),'research.lock'):write_json(file(root,s['id']),s)
    return summary(s)
def summary(s):
    return {k:v for k,v in s.items() if k!='contract'}|{'workspace':s['contract']['workspace'],'metric':s['contract']['metric'],'budget':s['contract']['budget'],'source':s['contract']['source']}
def trial(root,id,method):
    check(root,'research');require(method in METHODS-{'last'},'Unsupported candidate; arbitrary code not accepted')
    with mutex(Path(root),'research.lock'):
        s=read(root,id);scope(root,s['contract']['workspace']);c=s['contract'];require(s['status']=='open' and len(s['trials'])<c['budget'],'Experiment closed or budget exhausted');require(method not in [r['method'] for r in s['trials']],'Candidate already evaluated')
        v=score(c['series'],c['validation_start'],c['holdout_start'],method);improved=v<s['best_score'];s['trials'].append({'method':method,'validation_mae':v,'improved':improved})
        if improved:s['best'],s['best_score']=method,v
        write_json(file(root,id),s);return summary(s)
def finalise(root,id):
    check(root,'research')
    with mutex(Path(root),'research.lock'):
        s=read(root,id);scope(root,s['contract']['workspace']);require(s['status']=='open' and s['trials'],'Already closed or no trials');c=s['contract'];a=score(c['series'],c['holdout_start'],len(c['series']),'last');b=score(c['series'],c['holdout_start'],len(c['series']),s['best']);s['result']={'baseline_holdout_mae':a,'candidate_holdout_mae':b,'candidate':s['best'],'verdict':'candidate-for-review' if b<a and s['best']!='last' else 'retain-baseline','production_promotion':False};s['status']='closed';write_json(file(root,id),s);return summary(s)
