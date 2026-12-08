"""Future ordinary releases: scoped build/check/install, no automatic full regression."""
import argparse
import ctypes
import sys
from pathlib import Path
from builds import LAB, load, write
from acceptance import evidence, validate_plan, verify

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('action',choices=('preflight','build','check','install'))
    a.add_argument('--version',type=int,required=True)
    a.add_argument('--evidence',type=Path,required=True)
    a.add_argument('--previous-receipt',type=Path)
    o=a.parse_args(); out=evidence(o.evidence)
    if o.version<394: raise ValueError('Historical release tools and receipts stay unchanged')
    if o.action=='preflight':
        p,frames=validate_plan(out,o.version)
        print({'checks':p['requiredChecks'],'captures':len(frames),'budget':p['captureBudget']});return
    if o.action=='check':
        result=verify(out,o.version);write(out/'acceptance-verified.json',result);print(result);return
    sys.path.insert(0,str(LAB/'Tools/UI298'))
    import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=out; release.DEST=LAB/f'Builds/Wayfarer-Playable-{o.version}'
    if o.action=='install' and o.version==1009:
        from integrated1009 import PROGRAM
        release.DEST=(LAB/PROGRAM).parent
    if o.action=='install' and o.version==1010 and out.parent==LAB/'Automation/Evidence/IntegratedDeparture' and out.name in ('normal-r15','normal-r16','normal-r17'):
        release.DEST=LAB/'Builds'/('Wayfarer-Playable-1010-'+out.name[-3:].upper())
    if o.action=='install' and o.version==1011 and out.parent==LAB/'Automation/Evidence/IntegratedDeparture' and out.name in ('normal-r19','normal-r20','normal-r21'):
        release.DEST=LAB/'Builds'/('Wayfarer-Playable-1011-'+out.name[-3:].upper())
    if o.action=='build': release.build(o.version);return
    if o.previous_receipt is None: raise ValueError('Install needs the current desktop program receipt')
    prior=evidence(o.previous_receipt); old=load(prior)
    if not old.get('installed'): raise ValueError('Previous receipt is not an installed version')
    client=release.playable
    client.OUT,client.DEST,client.paths,client.OLD=out,release.DEST,release.paths,prior
    client.install(old['version'],o.version)

if __name__=='__main__': main()
