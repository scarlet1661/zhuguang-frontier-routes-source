"""Rebuild only the title on the pinned production runtime."""
import os
import shutil
import sys
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from VesselSwitch821.candidate import background_scope,game,observe,use_host_shell
from RockStation613.beacon_distance671 import build
from Workflow.builds import digest,load
from Workflow.public_release import HEADER
from Build516.benchmark import H

EV=LAB/'Automation/Evidence'
BASE=EV/'K01Release1000/normal'
OUT=EV/'PublicTitle1001'
SRC=Path('Plugins/WayfarerRuntime/Source')
TITLE=HEADER.with_name('WayfarerTitle316.inl')

def selection():
    baseline=load(BASE/'static.json')
    old=baseline['sourceHashes']
    assert baseline['version']==1000 and baseline['hashes']==load(BASE/'installed.json')['hashes']
    pins=load(BASE.parent/'production-selection.json')['sourcePaths']
    want=dict(old)
    assert HEADER.relative_to(SRC).as_posix() not in old
    for path in (TITLE,HEADER):
        want[path.relative_to(SRC).as_posix()]=digest(LAB/path)
    assert all(digest(LAB/pins.get(name,SRC/name))==h for name,h in want.items())
    return pins,want

def compile_title():
    pins,want=selection()
    out=OUT/'ordinary'
    if not (out/'build.json').is_file():
        if shell:=shutil.which('pwsh.exe'):
            os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
        use_host_shell()
        with background_scope(OUT,task='0.1.0 title'),observe.exterior.reserve('build'):
            game.guard.idle(H)
            build(out,809,isolated_sources={n:LAB/p for n,p in pins.items()},include_symbols=True)
    built=load(out/'build.json')
    assert built['hostRestored'] and built['sourceHashes']==want and digest(out/built['binary'])==built['sha256']
    print(built['sha256'],flush=True)

if __name__=='__main__':
    compile_title()
