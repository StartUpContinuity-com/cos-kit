"""Append-only publisher capability identities; customer can deactivate, never delete."""
from pathlib import Path
from .util import read_json,write_json,require,mutex

import json
CATALOGUE=json.loads((Path(__file__).parent/'capability-catalogue.json').read_text())
CORE=CATALOGUE['capabilities']; SKILLS=CATALOGUE['skills']; KIND=CATALOGUE['entities']
PROTECTED=frozenset(CORE)

def state(root):
    p=Path(root)/'config/capabilities.json'; s=read_json(p)
    if s is None:
        require(not (Path(root)/'active.json').exists(),'Capability registry missing; controlled recovery required')
        return {'schema':1,'known':sorted(CORE),'disabled':[],'events':[]}
    require(s.get('schema')==1 and set(s)=={'schema','known','disabled','events'},'Invalid capability registry')
    require(len(s['known'])==len(set(s['known'])),'Duplicate capability identity')
    require(set(s['known'])<=set(CORE),'Release cannot represent previously registered capabilities')
    require(set(s['disabled'])<=set(s['known']),'Unknown disabled capability')
    # Rebuild known from immutable release catalogue; no deletion operation exists.
    s['known']=sorted(set(s['known'])|set(CORE)); return s

def effective(s,name):
    require(name in CORE,'Unknown capability')
    return name not in s['disabled'] and all(effective(s,d) for d in CORE[name])

def check(root,name):
    require(effective(state(root),name),f'Capability inactive: {name}; existing records remain readable/exportable')

def change(root,name,enabled):
    import datetime
    require(name in CORE,'Unknown capability')
    with mutex(Path(root),'capability.lock'):
        s=state(root); disabled=set(s['disabled'])
        if enabled: disabled.discard(name)
        else: disabled.add(name)
        s['disabled']=sorted(disabled); s['events'].append({'capability':name,'enabled':enabled,'at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        write_json(Path(root)/'config/capabilities.json',s)
        return report(root)

def report(root):
    s=state(root); return [{'id':k,'protected':True,'enabled':k not in s['disabled'],'effective':effective(s,k),'requires':v} for k,v in CORE.items()]
