"""Prepare two reviewable launch-link proposals after MAIN223 visual approval."""
from pathlib import Path
import ast,struct,json,hashlib,shutil
L=Path(__file__).resolve().parents[1];E=L/'Automation/Evidence';D=E/'EngineerInstall223-20261029';OLD=E/'EngineerGait-20261028'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf-8')
v=read(D/'visual-review.json');assert v['passed'] and v['task']=='MAIN223'
assert not (D/'launch-before.json').exists()
tree=ast.parse((OLD/'install_shortcuts.py').read_text('utf-8'));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='link');ns={'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'reviewed-link-parser','exec'),ns);link=ns['link']
paths=[Path('C:/Users/A/Desktop/逐光：边境航线.lnk'),L/'启动逐光 Unreal 候选版.lnk'];rows=[]
for i,p in enumerate(paths,1):
 r=link(p);assert not r['runAs'] and 'PlayerData\\Standalone' in r['arguments']
 shutil.copy2(p,D/f'shortcut-before-{i}.lnk');rows.append(dict(path=str(p),sha256=sha(p),**r))
unity=Path('C:/Users/A/Desktop/逐光：边境航线（Unity 备用）.lnk');write(D/'launch-before.json',dict(links=rows,unityShortcut=str(unity),unityShortcutSha256=sha(unity)))
for n in ('runtime-package-verification','player-package-verification'):shutil.copy2(E/(n+'.json'),D/(n+'.json'))
s=(OLD/'stage_shortcuts.ps1').read_text('utf-8').replace('MAIN215','MAIN223');(D/'stage_shortcuts.ps1').write_text(s,'utf-8')
s=(OLD/'install_shortcuts.py').read_text('utf-8').replace('MAIN215','MAIN223').replace("run['scope']=='fixed-shipping-player-21' and [p['phase'] for p in run['phases']]==[21]", "run['scope']=='fixed-shipping-crew-21-23' and [p['phase'] for p in run['phases']]==[21,23]")
s=s.replace("assert read(HERE/'cpu-review.json')['passed'] and read(HERE/'cpu-review.json')['checks']==821", "assert read(HERE/'cpu-review.json')['passed'] and read(HERE/'installed.json')['assetCount']==12")
s=s.replace('20261028-161916-7e4a315c','20261029-135728-a9d1d170')
(D/'install_shortcuts.py').write_text(s,'utf-8')
print('Saved exact two-link baseline and fixed MAIN223 publishers; originals untouched.')
