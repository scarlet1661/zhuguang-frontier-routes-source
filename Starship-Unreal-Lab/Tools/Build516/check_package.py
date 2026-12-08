"""Read one staged UFS file from the actual test pak, without launching a client."""
import ctypes
import json
import os
from pathlib import Path

import benchmark as b


def main():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    out=b.E/'assets'
    result=b.release.read(out/'result.json')
    prime=b.release.read(b.E/'prime/result.json')
    assert result['passed'] and result['testOnly'] and result['compileCount']==0
    assert result['executableSHA']==prime['executableSHA']
    root=Path(result['output'])/'Windows'
    paks=list((root/'WayfarerCandidate/Content/Paks').glob('*.pak'))
    assert len(paks)==1
    target=out/'extracted';assert not target.exists()
    args=[str(b.ENGINE/'Binaries/Win64/UnrealPak.exe'),str(paks[0]),'-Extract',str(target),
          '-Filter=*Content/Vessels/C03/bindings.json','-unattended','-NoCrashDialog',
          '-notraceserver','-notracethreading','-traceautostart=0']
    code=b.g.hidden(args,b.L,dict(os.environ),'extract-ufs',out)
    assert code==0
    files=[p for p in target.rglob('*') if p.is_file()]
    assert len(files)==1 and files[0].name=='bindings.json'
    expected=out/'expected-bindings.json'
    source=b.L/'Content/Vessels/C03/bindings.json'
    assert files[0].read_bytes()==expected.read_bytes()!=source.read_bytes()
    assert json.loads(files[0].read_bytes())==json.loads(source.read_bytes())
    proof=dict(passed=True,testOnly=True,desktopEligible=False,clientLaunched=False,
        extracted=str(files[0]),extractedSHA=b.release.sha(files[0]),
        canonicalSHA=b.release.sha(source),pakSHA=b.release.sha(paks[0]),
        executableSHA=result['executableSHA'],compileCount=result['compileCount'],
        changedUfsPresent=True,gameplayMeaningUnchanged=True,personalSaveAccessed=False)
    b.release.write(b.E/'asset-package-check.json',proof)
    print(json.dumps(proof,ensure_ascii=False))


if __name__=='__main__':main()
