"""Bind the already authorized MAIN223 fixed acceptance to the verified new binary."""
from pathlib import Path
import json,hashlib,shutil,datetime
L=Path(__file__).resolve().parents[1];E=L/'Automation/Evidence';D=E/'EngineerInstall223-20261029'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf-8')
plan=read(E/'runtime-package-plan.json');package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json')
assert package['passed'] and static['passed'] and package['host']==plan['host'] and not package.get('testOnly')
assert plan['buildStatus']=='Automation/Evidence/EngineerInstall223-20261029/20261029-135728-a9d1d170/build-status.json'
exe=Path(static['executable']);digest=hashlib.sha256(exe.read_bytes()).hexdigest();assert static['candidate']==package['candidate']
auth=L/'Automation/shipping-acceptance-authorization.json';old=read(auth);assert old['consumed']
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
shutil.copy2(auth,D/f'acceptance-consumed-{stamp}.json')
write(auth,dict(task='MAIN223',scope='fixed-shipping-crew-21-23',executableSha256=digest,lowGpuGate=True,consumed=False,authorization='Existing user authorization: fixed ordinary-token background acceptance and release after pass; no windows, OS input or personal saves.'))
install=read(D/'installed.json');shutil.copy2(D/'installed.json',D/f'installed-before-{stamp}.json');install['runtime']=read(E/'runtime-candidate.json');write(D/'installed.json',install)
for name in ('runtime-package-plan','runtime-package-verification','player-package-verification'):
 shutil.copy2(E/(name+'.json'),D/(name+'-'+stamp+'.json'))
print('MAIN223 acceptance bound to '+digest)
