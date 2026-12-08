"""Retention at ownership boundaries: exact fixture duplicates, or signed-off storytelling frames."""
import os
import re
from pathlib import Path
if __package__:
    from .builds import BUILDS, EV, digest, load, write
else:
    from builds import BUILDS, EV, digest, load, write
from PIL import Image

def collect_fixture(fixture,capture,passed):
    if not passed:return 0
    fixture=Path(fixture);capture=Path(capture)
    if (fixture.resolve()!=fixture or not fixture.is_relative_to(BUILDS) or
        fixture.parent.parts[-2:]!=('Automation','Verification') or not re.fullmatch(r'save_package_[a-f0-9]{32}',fixture.name)
        or capture.resolve()!=capture or capture.parent!=EV/'ShippingAcceptance'):
        raise ValueError('Only fresh synthetic Shipping frames may be collected')
    count=0
    for src in fixture.glob('*.png'):
        dest=capture/src.name
        if src.is_symlink() or dest.is_symlink() or not dest.is_file() or digest(src)!=digest(dest):
            raise ValueError(f'Missing or changed evidence: {dest}')
        count+=src.stat().st_size;src.unlink()
    return count

def select_raw(purpose,files,keyframes):
    if purpose!='process-only':return set(files)
    if not keyframes or not set(keyframes)<=set(files):raise ValueError('Keyframe evidence required')
    return set(keyframes)

def finalize_process(capture,clip_json,apply=False):
    meta=load(clip_json); status=load(capture/'status.json')
    if capture.resolve()!=capture or capture.parent!=EV/'ShippingAcceptance' or Path(meta['capture'])!=capture:
        raise ValueError('Out-of-scope review')
    if not status['passed'] or status.get('pid') or status.get('mediaPurpose')!='process-only':
        raise ValueError('Only closed, explicitly process-only sessions may lose intermediate frames')
    frames=load(capture/'phase-36.json')['presentationMetrics']['images']
    names=[f['file'] for f in frames]
    if any(Path(n).name!=n or not n.endswith('.png') for n in names):raise ValueError('Invalid frame')
    base=clip_json.with_suffix('')
    with Image.open(base.with_suffix('.webp')) as clip:
        if clip.n_frames < meta['reviewFrames']-1:raise ValueError('Incomplete review film')
    if not base.with_name(base.name+'-frames.jpg').is_file():raise ValueError('No contact sheet')
    keys={f['file'] for f in meta['selected']}|{meta['snapshot']}
    # Never remove shots outside the interval actually represented in the clip.
    represented=meta['clipFiles']
    if not set(represented)<=set(names):raise ValueError('Unknown clip frame')
    keys |= set(names)-set(represented)
    keep=select_raw('process-only',names,keys)
    for n in keep:
        if not (capture/n).is_file():raise ValueError('Required raw frame missing')
    discard=[capture/n for n in set(names)-keep if (capture/n).is_file()]
    for f in discard:
        if f.is_symlink():raise ValueError('Linked raw frame')
    result={'purpose':'process-only','keep':sorted(keep),'removed' if apply else 'proposed':[f.name for f in discard],'bytes':sum(f.stat().st_size for f in discard)}
    if apply:
        write(capture/'media-retention.json',result)
        for f in discard:f.unlink()
    return result
