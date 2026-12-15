#!/usr/bin/env python3
"""Explicit local installation; no automatic image pull or system privilege change."""
import argparse, pathlib, subprocess, sys, shutil

def main():
    base=pathlib.Path(__file__).resolve().parent
    p=argparse.ArgumentParser()
    p.add_argument('--harness',default='all',choices=['all','deepseek','opencode','claude','codex','gemini'])
    p.add_argument('--profile',choices=['light','professional','advanced'],help='Defaults to existing profile, or professional on first install')
    p.add_argument('--public-key');p.add_argument('--development-unsigned',action='store_true');p.add_argument('--recover-bootstrap',action='store_true');p.add_argument('--install-podman',action='store_true');p.add_argument('--login',action='store_true');p.add_argument('--user-home',type=pathlib.Path,help='Isolated test home (no login/package-manager changes)');a=p.parse_args()
    if a.user_home and (a.install_podman or a.login):p.error('Isolated test home cannot request host package-manager or login changes')
    home=(a.user_home or pathlib.Path.home()).expanduser().absolute()
    if not home.is_dir():p.error('Create the selected home directory first')
    root=home/'.local/cos-kit'
    import json
    cfg=root/'config/tool-runtime.json';existing=json.loads(cfg.read_text()) if cfg.is_file() else {}
    profile=a.profile or existing.get('profile','professional')
    if existing and existing.get('profile')!=profile:p.error('Profile changes require reviewed reconfiguration; no installation performed')
    cmd=[sys.executable,str(base/'install.py'),'install','--harness',a.harness]
    if a.user_home:cmd+=['--user-home',str(home)]
    if a.public_key:cmd+=['--public-key',a.public_key]
    if a.development_unsigned:cmd+=['--development-unsigned']
    if a.recover_bootstrap:cmd+=['--recover-bootstrap']
    subprocess.run(cmd,check=True)
    launcher=root/'bin/cos-kit.py'
    def run(*args):subprocess.run([sys.executable,str(launcher),*args],check=True)
    run('tool','configure',profile)
    if a.install_podman and not shutil.which('podman'):run('tool','install-podman')
    else:run('tool','prerequisites')
    if a.login:run('tool','login')
    print('Register independently verified image digests and qualify the images before starting. No images pulled automatically.')
if __name__=='__main__':main()
