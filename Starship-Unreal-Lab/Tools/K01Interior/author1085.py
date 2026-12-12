"""Trace the installed selection back to creator manifests. Do not infer use from delivery."""
from pathlib import Path
import hashlib,json,sys,re
ROOT=Path(__file__).resolve().parents[2]
ART=ROOT.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1'
EV=ROOT/'Automation/Evidence/K01Interior1032'
def sha(f):
    with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def verify(folder):
    plan=(folder/'changes.json').read_text('utf-8')
    model=json.loads(plan)
    assert sha(folder/model['model'])==model['modelSHA256']
    used=set(re.findall('[0-9a-f]{64}',plan))
    report={}
    for d in sorted(ART.iterdir()):
        if not d.is_dir() or not re.search('candidate-h(19|2[0-6])-',d.name):continue
        sums=d/'SHA256SUMS.txt'
        receipt=d/'receipt.json'
        row=json.loads(receipt.read_bytes())
        seen=set();attached=[];missing=[];changed=[]
        if sha(sums) in used:attached.append(sums.name)
        for line in sums.read_text('utf-8-sig').splitlines():
            if not line.strip():continue
            digest,name=line.split(maxsplit=1)
            name=name.lstrip('*')
            path=(d/name).resolve()
            assert path.is_relative_to(d.resolve()) and not path.is_symlink()
            assert path not in seen
            seen.add(path)
            if not path.is_file():missing.append(name)
            elif sha(path)!=digest.lower():changed.append(name)
            elif digest.lower() in used:attached.append(name)
        print(d.name,len(seen),len(attached),len(missing),len(changed),flush=True)
        report[d.name]=dict(order=row.get('ticket'),catalog=sha(sums),receipt=sha(receipt),
           count=len(seen),linked=attached,missing=missing,changed=changed)
    assert len(report)>=15
    (folder/'creator-intake.json').write_text(json.dumps(report,indent=1,ensure_ascii=False),'utf8')
    assert all(not v['changed'] for v in report.values())
    return report
if __name__=='__main__':verify(EV/sys.argv[1])
