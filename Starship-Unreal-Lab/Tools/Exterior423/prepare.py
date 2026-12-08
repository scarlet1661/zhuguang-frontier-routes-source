"""Reuse the accepted exterior fixture, with only two same-camera T2 states."""
from pathlib import Path
import ast
import sys
sys.dont_write_bytecode = True
import common as c
import bundle

def main():
    native = bundle.identity(c.SHA)
    out = bundle.comparison_folder(c.SHA)
    out.mkdir(parents=True, exist_ok=True)
    fixture = out / 'WayfarerTerminal372Audit.inl'
    c.require(not fixture.exists(), 'Existing fixture retained')
    template = c.LAB / 'Tools/Exterior417/compare.inl.template'
    raw = template.read_text('utf-8')
    begin = raw.index('     const bool Hull=')
    end = raw.index('\n    }Parts.Add', begin)
    raw = raw[:begin] + '''     if(!Need(B.Num()==A.Num()+1,TEXT("R2 appends one private slot")))return Finish(false);
     for(int J=0;J<A.Num();++J)
      if(!Need(B[J].MaterialSlotName==A[J].MaterialSlotName&&B[J].MaterialInterface==A[J].MaterialInterface,TEXT("T2 reuses exact installed materials")))return Finish(false);
     if(!Need(B.Last().MaterialSlotName==FName(TEXT("mat_k01topaft_r2"))&&B.Last().MaterialInterface&&B.Last().MaterialInterface->GetPathName()==TEXT("/Game/Exterior423/Materials/MI_K01TopAftR2.MI_K01TopAftR2"),TEXT("R2 private surface material")))return Finish(false);
''' + raw[end:]
    pairs = '{TEXT("/Game/Exterior417/Meshes/batch_013_part_02484.batch_013_part_02484"),TEXT("/Game/Exterior423/Meshes/batch_013_part_02484.batch_013_part_02484")}'
    prior = c.LAB / 'Automation/Evidence/Exterior417/compare-prepared' / c.OLD_SHA / 'comparison.json'
    view = c.read(prior)['views']['rear']
    vec = lambda v: 'FVector(' + ','.join(f'{n:.9f}' for n in v) + ')'
    frames = [dict(name='rear-before', view='rear', candidate=False), dict(name='rear-after', view='rear', candidate=True)]
    cpp = ',\n'.join('{TEXT("%s"),%s,%s,%.9ff,%s}' % (f['name'],vec(view['eyeUeCm']),vec(view['targetUeCm']),view['horizontalFov'],'true' if f['candidate'] else 'false') for f in frames)
    raw = raw.replace('@@PARTS@@', pairs).replace('@@FRAMES@@', cpp)
    c.require('@@' not in raw, 'Unresolved fixture input')
    fixture.write_text(raw, encoding='utf-8')
    driver = Path(__file__).with_name('capture.py')
    ast.parse(driver.read_text('utf-8'))
    c.write(out/'comparison.json', dict(task='MAIN423', testOnly=True, baselineVersion=421,
        candidateManifestSha256=c.SHA, nativeReceiptSha256=c.sha(c.ROOT/'native/native-assets.json'),
        nativeFiles=native['files'], fixtureSha256=c.sha(fixture), views={'rear':view}, frames=frames,
        captureBudgetPerResolution=2, resolutions=[[1280,720],[1920,1080]],
        cameraSource=dict(path=str(prior),sha256=c.sha(prior)),
        reusedTemplate=dict(path=str(template),sha256=c.sha(template)),engineCompiled=False,gpuVerified=False))
    try:
        bundle.comparison_folder('0'*64)
    except RuntimeError:
        rejected = True
    else:
        rejected = False
    c.require(rejected, 'Wrong candidate accepted')
    c.write(c.ROOT/'prepare-check.json',dict(passed=True,plannedImages=4,wrongIdentityRejected=rejected,
        reusedGuards='Review381/Exterior417',sameCamera=True,noProductionChanges=True))
    print('Two-state same rear camera prepared; no game launched.')

if __name__ == '__main__':
    main()
