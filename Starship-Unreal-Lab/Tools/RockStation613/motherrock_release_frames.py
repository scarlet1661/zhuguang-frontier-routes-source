"""Identify the two-resolution, production-rim reference frames for the full rock replacement."""
from pathlib import Path

from candidate_review import game, observe_stop_request
from mouth624_review import same_view
from PIL import Image


out = game.lab/'Automation/Evidence/DriftCut719/whole-motherrock'
frames = ('approach-far.png','approach-near.png','berth-wide.png')


def stock_frames(folder,height,exe_sha):
    report_path = folder/'phase-108.json'
    report = game.read(report_path)
    metrics = report['presentationMetrics']
    safety=game.read(folder/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    assert not any(report[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    if not (report['actualPackagedClient'] and report['passed'] and metrics['rimAtBerth'] and
            metrics['wallAtBerth'] and metrics['photoSurface'] and metrics['arrived']):
        raise ValueError('Expected the installed rim, north wall and completed mine arrival')
    captures = game.read(folder/'captures.json')
    assert captures['clientSha256']==exe_sha
    samples = {s['file']:s for s in metrics['samples']}
    assert samples.keys()==set(frames)
    images={}
    for name in frames:
        image=folder/name
        with Image.open(image) as picture:
            assert picture.size==(height*16//9,height)
        sha=game.digest(image)
        if name in captures['images']:
            assert captures['images'][name]==sha
        images[name]=dict(path=str(image.relative_to(game.lab)),sha256=sha,sample=samples[name])
    return dict(phaseSHA=game.digest(report_path),installedRimConfirmed=True,frames=images)


if __name__=='__main__':
    observe_stop_request()
    release=game.read(game.lab/'Automation/Evidence/DeskHint720/normal/static.json')
    exe_sha=release['hashes'][game.exe.as_posix()]
    assert exe_sha==game.digest(Path(release['exe']))
    small=stock_frames(out/'single-component/shipping720',720,exe_sha)
    large_folder=out/'desktop-stock/1080'
    if not (large_folder/'phase-108.json').exists():
        game.capture('Cavern615',folder=large_folder,height=1080,base_version=720,
                     base_content_only=True,seed=game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json')
    large=stock_frames(large_folder,1080,exe_sha)
    for name in ('approach-near.png','berth-wide.png'):
        same_view(small['frames'][name]['sample'],large['frames'][name]['sample'])
    # Real-time arrival samples at the far threshold are a frame apart here.
    # Keep both as individual references; use the existing fixed-step pair for a
    # cross-resolution far silhouette, with its actual release version recorded.
    old=game.lab/'Automation/Evidence/BinFold715/normal'
    old_release=game.read(old/'static.json')
    paired_far={}
    for h in (720,1080):
        record=stock_frames(old/'shipping'/str(h),h,old_release['hashes'][game.exe.as_posix()])
        paired_far[str(h)]=record['frames']['approach-far.png']
    same_view(paired_far['720']['sample'],paired_far['1080']['sample'])
    same_view(paired_far['720']['sample'],small['frames']['approach-far.png']['sample'])
    game.write(out/'desktop-stock/baseline.json',dict(exeSHA=exe_sha,version=720,stockVisual='/Game/Inspection660/SM_MineRock_Foreground',
        smallOrigin='Stock layer positively identified in the earlier unmounted overlay trial; original PNGs reused.',
        largeOrigin='Base content only, ordinary executable, isolated save.',
        resolutions={'720':small,'1080':large},matchedAcrossResolutions=['approach-near.png','berth-wide.png'],
        farReference=dict(currentFrames='Individual references only; unequal approach positions.',
                          matchedFixedStepVersion=715,matchedFixedStepFrames=paired_far)))
