"""Manifest validation and deterministic generation. Never loads untrusted plugin code."""
from pathlib import Path
import json,re
from .util import require,ID,canonical
BASE=Path(__file__).parent

def load():
    data=json.loads((BASE/'services.json').read_text()); validate(data); return data

def validate(data):
    require(data.get('schema')==1,'Unknown tool manifest schema')
    services=data['services']; by={s['id']:s for s in services}
    require(len(by)==len(services),'Duplicate service')
    for s in services:
        require(ID.fullmatch(s['id']) and s['mode'] in ('boot','demand','job'),'Invalid service')
        require(s['memory_mb']>0 and s['cpus']>0,'Invalid resource limit')
        require(s['network']=='none' or ID.fullmatch(s['network']),'Invalid network')
        require(s['qualification'] in ('candidate','blocked'),'Invalid service status')
        require(s['network']!='egress' or s['qualification']=='blocked','Unqualified internet access refused')
        require(set(s['requires'])<=set(by),'Missing dependency')
        require(all(v.startswith('/') and '..' not in v.split('/') for v in s['volumes']),'Unsafe mount')
        require(s['port'] is None or 1<=s['port']<=65535,'Invalid port')
        require(s['mode']=='job' or s['health'] is not None or s['qualification']=='blocked','Missing health check')
        require(s['id']!='valkey' or s['network']=='none','Valkey must have no network')
    visiting=set(); done=set(); ordered=[]
    def visit(n):
        require(n not in visiting,'Service dependency cycle')
        if n in done:return
        visiting.add(n)
        for dep in by[n]['requires']:visit(dep)
        visiting.remove(n);done.add(n);ordered.append(n)
    for n in by:visit(n)
    ops=data['operations']; require(len({x['id'] for x in ops})==len(ops),'Duplicate operation')
    for o in ops:
        require(o['service'] in by and re.fullmatch(r'[a-z]+(?:\.[a-z]+)+',o['id']),'Unknown operation service')
        require(o['status'] in ('candidate','blocked','operator-only'),'Invalid operation status')
        require(o['status']!='candidate' or (o['handler'] and by[o['service']]['qualification']!='blocked' and o['effect'] in ('local-processing','read')),'Unsafe operation exposure')
    for p in data['profiles'].values():
        require(set(p['services'])<=set(by) and p['memory_mb']>0,'Invalid resource profile')
        for n in p['services']:require(set(by[n]['requires'])<=set(p['services']),'Profile misses dependency')
    return ordered

def policy(data):
    allowed=[o['id'] for o in data['operations'] if o['status']=='candidate']
    return 'package cos.gateway\nimport rego.v1\ndefault allow := false\nallowed := '+json.dumps(allowed)+'\nallow if {\n input.operation in allowed\n input.effect in {"read", "local-processing"}\n input.external == false\n}\n'

def generate(data):
    order=validate(data)
    text=['# Generated service catalogue','', '| Service | Mode | RAM limit MiB | Network | Qualification |','|---|---|---:|---|---|']
    for s in data['services']:text.append(f"| {s['id']} | {s['mode']} | {s['memory_mb']} | {s['network']} | {s['qualification']} |")
    text+=['','Candidate means code exists or is described, not that an image or host was qualified.']
    graph=['# Generated service dependency graph','','```mermaid','flowchart TD']
    for s in data['services']:
        graph.append(f"  {s['id']}[{s['id']}]")
        graph.extend(f"  {d} --> {s['id']}" for d in s['requires'])
    graph+=['```','']
    return {'services.md':'\n'.join(text)+'\n','dependency-graph.md':'\n'.join(graph),'tool-contracts.json':json.dumps({'schema':1,'load_order':order,'operations':data['operations']},indent=2)+'\n'}
