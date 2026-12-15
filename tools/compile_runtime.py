#!/usr/bin/env python3
"""Regenerate derived contracts and OPA policy from reviewed service catalogue."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'release/core'))
from cos_runtime.catalogue import load,generate,policy
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();data=load();outputs={ROOT/'generated'/k:v for k,v in generate(data).items()};outputs[ROOT/'release/core/cos_runtime/policy.rego']=policy(data)
for path,content in outputs.items():
    if a.check:
        if path.read_text()!=content:raise SystemExit('Generated drift: '+str(path))
    else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
print(f'{len(outputs)} generated artefacts '+('verified' if a.check else 'written'))
