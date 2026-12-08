"""Desktop publication of the final cockpit revision using the existing R17 rollback."""
import argparse
from pathlib import Path

from cockpit_r18 import LAB, install, synchronize_editor
from Workflow import cockpit1011_final as final
from Workflow.builds import load, digest, write


def takeover(revision):
    import verify
    record=LAB/final.NORMAL/'installed.json'
    installed=load(record)
    stage=load(LAB/final.NORMAL/'static.json')
    if not installed['installed'] or installed['hashes']!=stage['hashes']:
        raise ValueError('Expected the complete published cockpit')
    root=Path(installed['target']);exe=root/final.EXE
    actual=dict(stage,root=str(root),exe=str(exe))
    out=LAB/final.OUT/('desktop-entry-'+revision)
    out.mkdir(parents=True,exist_ok=True)
    identity=dict(program=str(record),programSHA256=digest(record),exeSHA256=digest(exe),
                  geometry=load(LAB/final.NATIVE/'cooked.json')['glbSHA256'])
    lock=out/'capture-input.json'
    if lock.exists() and load(lock)!=identity:raise ValueError('Installed cockpit changed for this capture')
    write(lock,identity)
    verify.ROOT=out
    verify.menu(actual,exe)
    receipt=out/'shipping/local/receipt.json'
    film=out/'review/launch-to-helm-1080p.mp4'
    metrics=load(receipt)['metrics']
    write(out/'capture-source.json',dict(passed=True,**identity,source='Public package hardlinked into a disposable profile',
          personalSaveAccessed=False,metrics=metrics,nativeReceiptSHA256=digest(receipt),videoSHA256=digest(film)))

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('action',choices=('freeze','check-editor','install','takeover'))
p.add_argument('--judgement')
p.add_argument('--max-review',type=Path)
p.add_argument('--revision',choices=('r19','r20','r21','r22'),default='r19')
if __name__=='__main__':
    args=p.parse_args()
    final.select_revision(args.revision)
    if args.action=='freeze':final.freeze(LAB)
    elif args.action=='check-editor':print(synchronize_editor(revision=args.revision,previous=final.BASE.name.removeprefix('normal-')))
    elif args.action=='takeover':takeover(args.revision)
    elif args.judgement and args.max_review:install(args.judgement,args.max_review,args.revision,final)
    else:p.error('install requires the primary visual judgement and the matching final peer review')
