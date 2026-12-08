"""Separate destination preserves the accepted settlement client and its saves."""
import build
from pathlib import Path
from bundle import launcher_files
import sys

OUT = build.runtime.EV/'LaneBerths'
HOST = build.LAB/'Builds/Wayfarer-LaneBerths/Windows'

def stage():
    build.OUT, build.HOST = OUT, HOST
    build.build()
    for name,src in launcher_files().items():
        data=src.read_bytes()
        if name.endswith('.cmd'): data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
        dst=HOST/name
        dst.parent.mkdir(exist_ok=True,parents=True)
        dst.write_bytes(data)
    mount_finish()

def mount_finish():
    evidence=build.runtime.EV
    first=Path(build.runtime.load(evidence/'K01HullFinish/selected-assets.json')['directory'])
    mounts=[first]
    proof=evidence/'K01WholeHullFinish/review.json'
    if proof.exists():
        review=build.runtime.load(proof)
        final=Path(build.runtime.load(proof.parent/'selected-assets.json')['directory'])
        assert first.name==review['base'] and final.name==review['mount']
        assert build.runtime.digest(final/'mounted/files.json')==review['verifiedMount']
        mounts.append(final)
    for mount in mounts:
        bundle=mount/'bundle'
        for name,sha in build.runtime.load(bundle/'files.json').items():
            dst=HOST/'WayfarerCandidate/Content/Paks'/name
            build.runtime.exact_link(bundle/name,dst)
            assert build.runtime.digest(dst)==sha
    build.runtime.write(OUT/'finish.json',dict(root=str(HOST),mount=mounts[-1].name,
        launcher=str(HOST/'Local-Two-Pilots.cmd')))

if __name__=='__main__':
    if '--finish-only' in sys.argv:mount_finish()
    else:stage()

