"""Stable CLI for memory and bounded research; administrative review stays outside MCP."""
import argparse
from pathlib import Path
from . import knowledge as k,research as r
from .util import read_json
from .cli import operator

def memory(root,argv):
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='action',required=True)
    q=s.add_parser('propose');q.add_argument('workspace');q.add_argument('file',type=Path)
    q=s.add_parser('import-everos');q.add_argument('workspace');q.add_argument('file',type=Path)
    for a in ('approve','revoke'):
        q=s.add_parser(a);q.add_argument('workspace');q.add_argument('id');q.add_argument('digest')
    q=s.add_parser('search');q.add_argument('workspace');q.add_argument('query',nargs='?',default='');q.add_argument('--limit',type=int,default=10)
    a=p.parse_args(argv)
    if a.action=='search':return k.search(root,a.workspace,a.query,a.limit)
    if a.action=='propose':
        d=read_json(a.file);return k.propose(root,a.workspace,d['kind'],d['body'],d['source'],d.get('classification','internal'))
    if a.action=='import-everos':return k.ingest_export(root,a.workspace,a.file)
    # Show exact content before confirmation; CLI is not a strong user-presence boundary.
    import json,sys
    rec=next((x for x in k.load(root,a.workspace)['records'] if x['id']==a.id),None)
    if rec is None or rec['digest']!=a.digest:raise ValueError('Record/digest mismatch')
    print(json.dumps(rec,ensure_ascii=True),file=sys.stderr);operator(a.action+' this exact memory record');return k.review(root,a.workspace,a.id,a.digest,a.action)
def research(root,argv):
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='action',required=True)
    q=s.add_parser('create');q.add_argument('workspace');q.add_argument('file',type=Path);q.add_argument('--budget',type=int,default=4)
    q=s.add_parser('trial');q.add_argument('id');q.add_argument('method')
    for a in ('show','finalise'):q=s.add_parser(a);q.add_argument('id')
    a=p.parse_args(argv)
    if a.action=='create':
        d=read_json(a.file);return r.create(root,a.workspace,d['series'],d['source'],a.budget)
    if a.action=='trial':return r.trial(root,a.id,a.method)
    if a.action=='finalise':return r.finalise(root,a.id)
    from .capabilities import check
    check(root,'research');return r.summary(r.read(root,a.id))
