"""Isolate the visible Beichen tank cluster's LOD using the existing MAIN646 observer."""
import os
import sys
from pathlib import Path

from hangar646 import game, normal, out as previous, probe, read, ref, seed, sha, validate, write

out=previous.parent/'Tank647'
bundle=out/'bundle'
piece='outer_hub/reuse00'


def identity():
    return dict(base=ref(normal),observer=ref(previous/'build/build.json'),seed=ref(seed),
                table=ref(bundle/'assembly.json'),overlay=ref(bundle/'files.json'))


def retained(source, destination):
    if destination.exists():
        assert destination.samefile(source)
    else:
        os.link(source,destination)


def prepare():
    bundle.mkdir(parents=True,exist_ok=True)
    base=previous/'bundle'
    table=read(base/'assembly.json')
    row,=[r for r in table['pieces'] if r['id']==piece]
    assert row['forcedLod']==3 and row['asset']=='/Game/World428/Reuse/SM_W02_Meadow_Tanks'
    row['forcedLod']=1
    write(bundle/'assembly.json',table)
    name='Cavern613_P'
    for ext in ('.utoc','.ucas'):
        original=base/(name+ext)
        assert sha(original)==read(base/'files.json')[original.name]
        retained(original,bundle/original.name)
    manifest=(base/'pak.txt').read_text('utf8')
    assert manifest.count(str(base/'assembly.json'))==1
    listing=bundle/'pak.txt'
    listing.write_text(manifest.replace(str(base/'assembly.json'),str(bundle/'assembly.json')),'utf8')
    with game.reserve('cook'):
        game.run_tool([str(game.engine/'UnrealPak.exe'),str(bundle/(name+'.pak')),'-Create='+str(listing),
                       '-unattended','-NoCrashDialog','-notraceserver'],game.host,'pak',bundle)
    write(bundle/'files.json',{p.name:sha(p) for p in (bundle/(name+ext) for ext in ('.pak','.ucas','.utoc'))})
    (out/'build').mkdir(exist_ok=True)
    for f in ('build.json',probe.EXE.name):
        retained(previous/'build'/f,out/'build'/f)
    write(out/'inputs.json',identity())


if __name__=='__main__':
    if sys.argv[1]=='prepare':
        prepare()
    else:
        probe.capture(out,normal,identity,validate,'MAIN647',bundle=bundle,seed=seed,height=int(sys.argv[1]))
