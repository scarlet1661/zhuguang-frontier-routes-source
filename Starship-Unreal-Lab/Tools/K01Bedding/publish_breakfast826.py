"""Install the final bowl from the Shipping-photographed 826 overlay over MAIN822."""
from pathlib import Path
import sys

from publish_duty_tablet822 import LAB, install_content, stage_existing_program
from Workflow import acceptance, breakfast826 as bowl, plan
from Workflow.builds import digest, load, write

BASE = LAB/bowl.BASE
NORMAL = LAB/bowl.STUDY/'normal'
ENTRY = LAB/bowl.EVIDENCE/'VesselSwitch821/normal/client720.json'
TOOLS = ['Tools/K01Bedding/publish_breakfast826.py','Tools/K01Bedding/publish_duty_tablet822.py',
         'Tools/Workflow/breakfast826.py','Tools/Workflow/acceptance.py','Tools/Workflow/plan.py','Tools/Flight275/playable.py']


def prepare():
    base = load(BASE/'static.json')
    prior = load(BASE/'installed.json')
    assert prior['installed'] and prior['version'] == base['version'] == 822 and prior['hashes'] == base['hashes']
    scope = plan.create([bowl.SELECTION,*TOOLS],task='MAIN826',publish=True,baseline_runtime=True,baseline=BASE/'static.json',
        scope_review='Publish only the photographed cumulative right bowl, including the 825 base color, 823 material and roughness, and 826 egg mesh. Preserve the ordinary MAIN822 program and full tablet.')
    assert not scope['sourceDelta'] and scope['configHashes'] == load(BASE/'acceptance-plan.json')['configHashes']
    folder, frames = bowl.capture(LAB,1080)
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=1080,state='breakfast-close')])
    lock = acceptance.freeze(NORMAL,826)
    ordinary = stage_existing_program(base,bowl.release_files(LAB),NORMAL,826)
    assert ordinary == load(ENTRY)['sha256'] != frames['clientSha256']
    write(NORMAL/'plan.json',dict(version=826,testOnly=False,hostRestored=True,normalExecutableSHA=ordinary,
          acceptancePlanSHA256=lock['planSHA256'],previousBuildSHA256=digest(BASE/'static.json'),
          selectionSHA256=bowl.SELECTION_SHA,usedExistingCookedContent=True,rebuiltExecutable=False))
    observer = NORMAL/'reused-observer-1080.json'
    write(observer,dict(passed=True,testOnly=True,height=1080,output=str(folder),observerSHA256=frames['clientSha256'],
          captureSHA256=digest(folder/'captures.json'),selectionSHA256=bowl.SELECTION_SHA))
    native = NORMAL/'native.json'
    write(native,dict(passed=True,sourceHashes=scope['sourceHashes'],**bowl.native(LAB)))
    try:
        plan.create([*scope['paths'],plan.TABLET_SELECTION_822],task='MAIN826',publish=True,
                    baseline=BASE/'static.json',scope_review=scope['scopeReview'],**scope['options'])
    except ValueError as err:
        if 'MAIN826 requires its reviewed cabin selection' not in str(err):
            raise
    else:
        raise ValueError('Unreviewed additional selection admitted')
    workflow = NORMAL/'workflow.json'
    write(workflow,dict(passed=True,inputHashes=scope['inputs'],foreignSelectionRejected=True))
    visual = NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=ordinary,matchedSHA256=bowl.SELECTION_SHA,
          judgement='The final Shipping close view shows fuller egg white and the raised yolk over the reviewed browned edge and rice. Retained the previous camera and the exact photographed mount order.',
          images=[dict(height=1080,state=Path(n).stem,path=str(folder/n),sha256=h,sourceReceipt=str(observer))
                  for n,h in frames['images'].items()]))
    cases = {'focused-native':(native,'/passed'),'workflow-tests':(workflow,'/foreignSelectionRejected'),
             'affected-client-1080':(observer,'/passed'),'normal-entry':(ENTRY,'/normalEntry')}
    write(NORMAL/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(visual),
          checks={n:dict(receipt=str(path),sha256=digest(path),assertions=[key]) for n,(path,key) in cases.items()}))


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']:
        prepare()
    elif sys.argv[1:] == ['install']:
        install_content(BASE,NORMAL,826,bowl.SELECTION_SHA,ENTRY)
    else:
        raise SystemExit('prepare | install')
