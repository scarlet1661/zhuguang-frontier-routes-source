"""MAIN411 minimal delta acceptance; no production install or client rebuild."""
import argparse
import ctypes
from pathlib import Path
import shutil
import sys
import delta as d

def setup(digest):
    a=d.adapter(digest)
    sys.modules['material_adapter']=a
    import native
    sys.modules['native']=native
    sys.path.insert(0,str(d.LAB/'Tools/Exterior409'))
    import bundle,compare,capture
    bundle.HOST=d.HOST;bundle.OUT=d.OUT;bundle.native=native;bundle.adapter=a
    compare.OUT=d.OUT;compare.adapter=a
    capture.ROOT=d.OUT;capture.configure(digest)
    return native,bundle,compare,capture

def prepare(digest):
    native,bundle,compare,capture=setup(digest)
    receipt=d.OUT/'native'/digest/'native-assets.json'
    plan=compare.prepare(digest,receipt)
    oldfolder=d.OLDOUT/'compare-prepared'/d.OLD
    d.require(d.sha(capture.PROBE)==d.sha(oldfolder/'WayfarerTerminal372Audit.inl'),
              'C++ fixture changed: old executable cannot be reused')
    original=d.read(oldfolder/'shipping/build.json')
    binary=oldfolder/'shipping'/capture.EXE.name
    d.require(original['sha']==d.sha(binary)=='c77b396e409650537753e16abce2656fb8f5560e874d6fe3a4709ee2e32ac8f6',
              'Prior compiled executable identity differs')
    d.require({k.removeprefix('WayfarerRuntime/'):v for k,v in original['productionSources'].items()}==capture.sources(),
              'Production sources changed; cannot reuse executable')
    d.require(original['testOnly'] and original['hostRestored'] and not original['installed'],'Invalid test executable')
    target=capture.OUT/'shipping';d.require(not target.exists(),'Existing preparation retained')
    target.mkdir()
    shutil.copyfile(binary,target/binary.name)
    shutil.copyfile(oldfolder/'shipping/build.json',target/'build.json')
    d.write(capture.OUT/'audit-inputs.json',capture.inputs())
    d.write(capture.OUT/'binary-reuse.json',dict(task='MAIN411',sourceBuildReceipt=str(oldfolder/'shipping/build.json'),
        sourceBuildSha256=d.sha(oldfolder/'shipping/build.json'),sha256=original['sha'],
        sameFixtureSha256=d.sha(capture.PROBE),sourceFiles=len(original['productionSources']),
        reason='Only one mesh normal basis changed. C++ fixture, paths, slots, cameras, production sources identical.',
        compiledThisRound=False,testOnly=True,installed=False))
    return dict(prepared=True,compiledThisRound=False,folder=str(capture.OUT))

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['cpu','native','bundle','prepare','capture'])
    p.add_argument('--sha',required=True)
    p.add_argument('--height',type=int,choices=[720,1080],default=720)
    o=p.parse_args()
    if o.action=='cpu':
        d.require(not (d.OUT/'cpu.json').exists(),'Completed CPU receipt retained')
        result=d.inspect(o.sha)
        d.write(d.OUT/'package-files.json',d.inventory(d.PACKAGE,o.sha));d.write(d.OUT/'cpu.json',result)
    elif o.action=='prepare':result=prepare(o.sha)
    else:
        native,bundle,compare,capture=setup(o.sha)
        if o.action=='native':result=native.run(o.sha)
        elif o.action=='bundle':result=bundle.run(o.sha)
        else:result=capture.capture(o.height)
    import json
    print(json.dumps(result,ensure_ascii=False,indent=2))
