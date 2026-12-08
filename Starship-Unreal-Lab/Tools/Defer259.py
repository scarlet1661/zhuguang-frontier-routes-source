"""Record user's explicit GPU deferral. Never launches a client or writes a save."""
import ast, struct
from pathlib import Path
from Release259 import LAB,E,OUT,CPU,read,write,sha,check,retained_flow

check();retained_flow()
approval=LAB/'Automation/shipping-acceptance-authorization.json'
a=read(approval)
assert a['task']=='MAIN259' and not a['consumed'] and not a.get('evidence')
gate=E/'FramePacing/gpu-gate-20261031-004949.json'
g=read(gate);assert g['state']=='waiting' and len(g['samples'])>20
assert (LAB/'Automation/stop-shipping-acceptance').read_text('utf-8-sig').startswith('MAIN259:')
write(OUT/'deferred-authorization.json',a)
a.update(consumed=True,cancelled=True,reason='User continues GPU computing and explicitly keeps existing desktop',gpuGate=str(gate),clientLaunched=False)
write(approval,a)
tree=ast.parse((E/'EngineerGait-20261028/install_shortcuts.py').read_text('utf-8'))
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='link')
ns={'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'existing-link-parser','exec'),ns)
links=[]
for p in (Path('C:/Users/A/Desktop/逐光：边境航线.lnk'),LAB/'启动逐光 Unreal 候选版.lnk',Path('C:/Users/A/Desktop/逐光：边境航线（Unity 备用）.lnk')):
    links.append(dict(path=str(p),sha256=sha(p),**ns['link'](p)))
assert all('main233-r2' in row['target'] for row in links[:2])
package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json')
write(OUT/'status.json',dict(task='MAIN259',state='deferred-by-user',desktopChanged=False,
    cpuRun=str(CPU),candidate=package['candidate'],executable=static['executable'],executableSha256=sha(Path(static['executable'])),
    sourceCheck=True,packageCheck=package['passed'],staticCheck=static['passed'],gpuVerified=False,clientLaunchedR2=False,
    retainedFlowEvidence=str(E/'ShippingAcceptance/20261031-002502-27f62cf3'),retainedPhases=[0,1,2,3,4],
    initialCandidatePhase5Failed=True,scope='UI chip fix and obsolete audit correction only; r2 awaits real viewport confirmation',
    remaining=['r2 Shipping 5-9 and inspect 720p/1080p trade chips','crew21/23','flight28/29 1080p and720p plus paired luminance and visual review','publish only two launch links preserving UserDir'],
    stopMarker='Automation/stop-shipping-acceptance',gpuGate=str(gate),backgroundGpuWaitStopped=True,
    links=links,personalSaveAccessed=False,unityChanged=False,claudeChanged=False,
    cleanup='Automation/Evidence/Cleanup-20261031-005244-455/result.json'))
print('MAIN259 deferred; both Unreal shortcuts remain MAIN233-r2; candidate retained, no client launched')
