"""Preserve the failed build; repair include ordering and one audit-local shadow."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
OUT=LAB/'Automation/Evidence/Quantum441/compile-r1'
def sha(b):return hashlib.sha256(b).hexdigest()
def edit(p,old,new):
    b=p.read_bytes();assert b.count(old)==1,p
    p.write_bytes(b.replace(old,new))
def main():
    assert not OUT.exists();OUT.mkdir(parents=True)
    rows={}
    names=('Catalog','ClientHUD','ColdChain','Economy','Engineer','Interface226','Interface231','PackageAudit','Session')
    for name in names:
        p=SRC/'Private'/('Wayfarer'+name+'.cpp');before=p.read_bytes();lines=before.splitlines(keepends=True)
        own=('#include "Wayfarer'+name+'.h"').encode();indices=[i for i,l in enumerate(lines) if l.strip()==own]
        assert len(indices)==1 and 0<indices[0]<7
        index=indices[0];assert all(l.startswith(b'#include ') for l in lines[:index+1])
        after=b''.join([lines[index],*lines[:index],*lines[index+1:]])
        assert after.splitlines(keepends=True)[index+1:]==lines[index+1:]
        (OUT/p.name).write_bytes(before);p.write_bytes(after)
        rows['Private/'+p.name]=dict(before=sha(before),after=sha(after),ownHeaderFirst=True,followingBytesUnchanged=True)
    p=SRC/'Private/WayfarerRapid441Audit.inl';b=p.read_bytes();assert b.count(b'AfterShot')==3
    (OUT/p.name).write_bytes(b);p.write_bytes(b.replace(b'AfterShot',b'RapidAfterShot'))
    rows['Private/'+p.name]=dict(before=sha(b),after=sha(p.read_bytes()),auditLocalRenameOnly=True)
    (OUT/'delta.json').write_text(json.dumps(dict(passed=True,changes=rows,failedLog='Quantum441/normal/cook-214448.log',gameplayBodyChanged=False),indent=2)+'\n',encoding='utf-8')
    for name in ('capture441.py','release441.py'):
        edit(Path(__file__).with_name(name),b"OUT=E/'normal'",b"OUT=E/'normal-r1'")
    p=LAB/'Tools/Session370/capture.py'
    old=b"(LAB/'Automation/Evidence/Quantum441/normal').resolve(): (441, 'Quantum441'),"
    edit(p,old,old+b"\n            (LAB/'Automation/Evidence/Quantum441/normal-r1').resolve(): (441, 'Quantum441'),")
    print('Preserved failure and repaired nine include prefixes plus audit-local name.')
if __name__=='__main__':main()
