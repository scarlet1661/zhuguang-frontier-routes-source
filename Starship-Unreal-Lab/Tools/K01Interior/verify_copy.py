"""Recreate and check only the files mounted for a recorded shot set, without launching it."""
import os,sys,tempfile
from pathlib import Path
from capture import CONTENT, FLIGHT, OUT, RELEASE, baseline, load, mount, verify, write
def verify_copy(step):
    record=load(RELEASE/'static.json')
    build=load(OUT/'client/build.json')
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        root=Path(tmp)
        for key in record['hashes']:
            if key not in (baseline.EXE,FLIGHT) and not key.startswith(CONTENT+'Paks/K01HelmNative_999_P.'):
                continue
            src=OUT/'client'/build['binary'] if key==baseline.EXE else Path(record['root'])/key
            dst=root/key
            assert dst.resolve().is_relative_to(root)
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
        for zone in step.split('-')[1:]:
            mount(root,zone,load(root/FLIGHT)['anchorOrigin'])
        audit=verify(OUT,step,RELEASE,staged_root=root)
        write(OUT/step/'reconstructed.json',audit)
        if not audit['passed']:raise ValueError(audit['errors'])
        print('PASS',audit['zones'],audit['interiorModules'])
if __name__=='__main__':
    verify_copy(sys.argv[1])
