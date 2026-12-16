#!/usr/bin/env python3
"""Explicit local installation and self-setup; no automatic image pull or silent privilege change.

Flow: detect installed harnesses (CLI binaries and desktop apps) -> install signed package ->
attach discovery stubs -> configure tool runtime -> offer consent-gated installation of
missing prerequisites (e.g. Podman). Desktop apps are reported for awareness only.
"""
import argparse, json, pathlib, subprocess, sys, shutil

def say(msg=''):
    print(msg, flush=True)

def run(args, quiet=False):
    r=subprocess.run(args,check=True,capture_output=True,text=True)
    if not quiet and r.stdout.strip():
        try: return json.loads(r.stdout)
        except ValueError: say(r.stdout.rstrip())
    return None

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
    # --- 1. Detection pass (read-only): what is already on this machine? ---
    plan_cmd=[sys.executable,str(base/'install.py'),'plan','--harness',a.harness]
    if a.user_home:plan_cmd+=['--user-home',str(home)]
    detected=run(plan_cmd)
    cli=sorted(h for h,v in detected['host_binaries'].items() if v)
    det=detected.get('desktop_apps') or {}
    apps=det.get('apps',{}); possible=det.get('possible_ai_apps',[])
    say('COS Kit setup — checking this machine first (nothing written yet):')
    say('  CLI harness binaries found : '+((', '.join(cli)) if cli else 'none on PATH'))
    say('  Harness desktop apps found : '+((', '.join(sorted(v['app'] for v in apps.values()))) if apps else 'none from the supported catalogue'))
    if possible:
        names=', '.join(sorted({p['entry'][:-len('.desktop')] if p['entry'].endswith('.desktop') else p['entry'] for p in possible})[:6])
        say('  Possible AI-assistant apps : '+names+' (recognised by name only; not managed)')
    say('  Podman                     : '+(shutil.which('podman') or 'not installed'))
    if a.install_podman and not shutil.which('podman'):
        say('  Will request your approval to install Podman with your distribution package manager.')
    if not cli and not apps:
        say('  No harnesses detected yet — COS Kit installs fine anyway and serves any')
        say('  supported harness the moment you install it (DeepSeek, OpenCode, Claude,')
        say('  Codex, Gemini CLI). Nothing here depends on what is already present.')
    say()
    import json
    cfg=root/'config/tool-runtime.json';existing=json.loads(cfg.read_text()) if cfg.is_file() else {}
    profile=a.profile or existing.get('profile','professional')
    if existing and existing.get('profile')!=profile:p.error('Profile changes require reviewed reconfiguration; no installation performed')
    # --- 2. Install the signed package and attach discovery stubs ---
    cmd=[sys.executable,str(base/'install.py'),'install','--harness',a.harness]
    if a.user_home:cmd+=['--user-home',str(home)]
    if a.public_key:cmd+=['--public-key',str(a.public_key)]
    if a.development_unsigned:cmd+=['--development-unsigned']
    if a.recover_bootstrap:cmd+=['--recover-bootstrap']
    result=run(cmd)
    say('Installed COS Kit '+result['version']+' (trust: '+result['trust']+')')
    say('  Business data, skills, workspaces and vault are preserved on every update.')
    # --- 3. Configure the tool runtime and finish self-setup ---
    launcher=root/'bin/cos-kit.py'
    conf=run([sys.executable,str(launcher),'tool','configure',profile])
    say('Tool runtime profile: '+profile+' — '+(str(len(conf.get('enabled',[])))+' tools enabled' if isinstance(conf,dict) else 'configured')+' (no images pulled; nothing starts until a reviewed image lock exists)')
    if a.install_podman and not shutil.which('podman'):run([sys.executable,str(launcher),'tool','install-podman'])
    else:
        run([sys.executable,str(launcher),'tool','prerequisites'])
        if not shutil.which('podman'):
            say('Optional container runtime: Podman is not installed. To request a consent-gated')
            say('installation via your system package manager, re-run setup with --install-podman.')
    if a.login:run([sys.executable,str(launcher),'tool','login'])
    res=result.get('detected_desktop_apps') or {}
    rapps=res.get('apps',{}); rpossible=res.get('possible_ai_apps',[])
    if rapps:
        say('Desktop harness apps detected: '+(', '.join(sorted(v['app'] for v in rapps.values()))))
        say('  Reported for awareness; desktop apps receive no managed stubs until they ship')
        say('  a skills interface COS Kit can manage (docs/SKILLS.md).')
    if rpossible:
        say('Possible AI-assistant desktop apps (recognised by name only): '+
            ', '.join(sorted({p['entry'][:-len('.desktop')] if p['entry'].endswith('.desktop') else p['entry'] for p in rpossible})[:6]))
        say('  These are unrecognised to COS Kit; nothing is integrated or modified for them.')
    say('Next: restart your harness and ask it to load the cos-start skill.')
    say('Verify with: python3 "'+str(launcher)+'" kit doctor')
    say('Optional brand alignment: give your agent a website link, CSS file or example document and ask it to run the cos-brand skill (it asks before any network fetch). Skipping is fine.')
if __name__=='__main__':main()
