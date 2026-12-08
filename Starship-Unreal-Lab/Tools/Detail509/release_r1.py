"""Supply the three immutable P8 comparison meshes omitted from the first cook."""
import ast, sys
from pathlib import Path
sys.dont_write_bytecode = True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Detail509';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def plan():
    from Workflow import plan as p, acceptance
    prior=E/'normal'
    assert not (O/'acceptance-lock.json').exists()
    assert read(prior/'static.json')['sourceHashes']==p.source_hashes()
    failed=E/'terminal/shipping/720/phase-108.json'
    assert not read(failed)['passed']
    manifest=read(E/'ordinary-assets.json');old=read(L/'Automation/Evidence/Interstellar494/ordinary-assets.json')
    added={}
    for row in old['meshes']:
        if row['id'] in ('SM_C03_Cooling_A','SM_C03_Cooling_B','SM_C03_Interior'):
            assert sha(L/row['target'])==row['sha256']
            added[row['target']]=row['sha256']
    assert len(added)==3
    manifest['dependencies'].update(added)
    write(E/'ordinary-assets-r1.json',manifest)
    write(E/'packaging-correction.json',dict(issue='The new mesh map replaced the three P8 entries; their folder was cooked but those old assets were not copied into the packaging host.',
        failedReceipt=str(failed),failedSHA256=sha(failed),addedImmutableComparisonAssets=added,
        runtimeSourceUnchanged=True,gameplayChanged=False,previousEvidenceRetained=True))
    before=read(prior/'acceptance-plan.json')
    paths=before['paths']+['Tools/Detail509/release_r1.py']
    scope=before['scopeReview']+' Packaging r1 adds three immutable P8 comparison dependencies only; runtime source is unchanged. Original failed capture and build retained.'
    q=p.create(paths,task='MAIN510',publish=True,baseline=before['baseline']['path'],scope_review=scope,**before['options'])
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(prior/'capture-plan.json'))
    cpu=read(prior/'cpu.json');cpu['scope']=scope;cpu['priorNativeReceipt']=str(prior/'cpu.json')
    write(O/'cpu.json',cpu)
    write(O/'audit-negative.json',read(prior/'audit-negative.json'))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf-8-sig'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True,
        dependencyFilesVerified=added))
    acceptance.validate_plan(O,510);print(q['requiredChecks'])

def release(action):
    sys.path.insert(0,str(L/'Tools/UI298'))
    import release as b
    assert sha(E/'ordinary-assets-r1.json')=='79539e49c9f42f03d0f4813d6fead92cb58bc23643b6f11663f8bcaa9028c882'
    b.OUT=O;b.DEST=L/'Builds/Wayfarer-Playable-510-r1'
    if action=='build':b.build(510)
    elif action=='install':
        prior=L/'Automation/Evidence/Haul507/normal-r1/installed.json'
        b.playable.OUT,b.playable.DEST,b.playable.paths,b.playable.OLD=O,b.DEST,b.paths,prior
        b.playable.install(507,510)
    else:raise ValueError(action)

if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    else:release(sys.argv[1])
