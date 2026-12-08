"""Read-only MAIN514 texture delta checks; appearance still needs client review."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from handoff import ART, guarded, verify
from builds import digest, load, write
CONTRACT = LAB/'Docs/ArtContracts/ART-SHIP-C03-surface-finish-main514.json'


def pixels(path):
    with Image.open(path) as im:
        if im.format != 'PNG' or im.mode != 'RGB':
            raise ValueError('Expected RGB8 PNG without alpha: '+str(path))
        return np.array(im)


def delta(before_bc, before_orm, bc, orm, mask=None):
    if not (bc.shape == orm.shape == before_bc.shape == before_orm.shape):
        raise ValueError('Texture dimensions differ from the unchanged UV atlas')
    if not np.array_equal(before_orm[:, :, 0], orm[:, :, 0]):
        raise ValueError('Protected AO/R channel changed')
    changed = np.any(bc != before_bc, axis=2) | np.any(orm != before_orm, axis=2)
    if mask is not None:
        if mask.shape != changed.shape:
            raise ValueError('Scope mask dimensions differ')
        if np.any(changed & ~mask):
            raise ValueError('Changed texels outside declared scope/dilation mask')
    return dict(changedTexels=int(changed.sum()), aoUnchanged=True,
                declaredScopeRespected=mask is not None,
                appearanceAccepted=False)


def inspect(package, sha, kind, bc_name, orm_name, mask_name, report):
    package = package.absolute()
    if report.resolve().is_relative_to(package.resolve()):
        raise ValueError('Report must be outside the frozen package')
    entries = verify(package, sha)
    c = load(CONTRACT)
    expected = Path(c['primary' if kind == 'exterior' else 'backup']['outputDirectory'])
    # Repair directories may use an explicit revision suffix, but never another asset.
    if package.parent != expected.parent or not package.name.startswith(expected.name):
        raise ValueError('Not a MAIN514 candidate directory')
    names = [bc_name, orm_name] + ([mask_name] if mask_name else [])
    if any(n not in entries for n in names):
        raise ValueError('Texture or scope mask is absent from frozen manifest')
    if bc_name == orm_name:
        raise ValueError('BC and ORM must be distinct maps')
    tex = c['baseline']['mainTextures' if kind == 'exterior' else 'backupTextures']
    originals = {Path(v['path']).stem.rsplit('_', 1)[-1]: v for v in tex}
    for v in originals.values():
        if digest(Path(v['path'])) != v['sha256']:
            raise ValueError('Frozen texture reference changed')
    bc, orm = (pixels(guarded(package/n, package)) for n in [bc_name, orm_name])
    mask = None
    if mask_name:
        with Image.open(guarded(package/mask_name, package)) as im:
            mask = np.any(np.array(im.convert('RGB')) != 0, axis=2)
    elif kind == 'deck':
        raise ValueError('Deck candidate requires its declared changed-region mask')
    result = delta(pixels(Path(originals['BC']['path'])), pixels(Path(originals['ORM']['path'])), bc, orm, mask)
    if max(bc.shape[:2]) > 2048:
        raise ValueError('Texture exceeds MAIN514 budget')
    result.update(structuralChecksPassed=True, package=str(package), packageSHA256SUMS=sha,
                  kind=kind, contractSHA256=digest(CONTRACT), textureSHA256={n:entries[n] for n in names},
                  maps={'BaseColor':bc_name,'ORM':orm_name},
                  dimensions=[int(bc.shape[1]),int(bc.shape[0])],
                  pending=['Review mask against actual Deck face/UV ownership when applicable',
                           'Native colour-space/compression/private bindings',
                           'Normal-distance visual benefit and mips in ordinary client'],
                  installed=False, unrealVerified=False, gpuVerified=False)
    write(report, result)
    return result


def self_test():
    # Known independent failures: AO repaint, unrelated atlas repaint, alpha map.
    bc=np.zeros((4,4,3),dtype=np.uint8); orm=np.full_like(bc,127)
    changed=bc.copy();changed[1,2]=[10,20,30]
    mask=np.zeros((4,4),dtype=bool);mask[1,2]=True
    assert delta(bc,orm,changed,orm,mask)['changedTexels']==1
    bad_ao=orm.copy();bad_ao[0,0,0]=126
    cases=[('AO repaint',lambda:delta(bc,orm,changed,bad_ao,mask)),
           ('outside scope',lambda:delta(bc,orm,np.full_like(bc,1),orm,mask)),
           ('atlas resize',lambda:delta(bc,orm,changed[:2],orm[:2],None))]
    rejected=[]
    for name,probe in cases:
        try:probe()
        except ValueError:rejected.append(name)
        else:raise AssertionError(name+' was accepted')
    with tempfile.TemporaryDirectory(prefix='Surface514-texture-') as tmp:
        p=Path(tmp)/'alpha.png';Image.new('RGBA',(4,4)).save(p)
        try:pixels(p)
        except ValueError:rejected.append('unexpected alpha')
        else:raise AssertionError('RGBA texture accepted')
    r=dict(passed=True,validLocalColourDeltaAccepted=True,rejected=rejected,
           candidateTested=False,gpuUsed=False)
    write(LAB/'Automation/Evidence/Surface514/checker-check.json',r)
    return r


if __name__ == '__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--self-test',action='store_true')
    a.add_argument('--package',type=Path);a.add_argument('--sha')
    a.add_argument('--kind',choices=['exterior','deck'])
    a.add_argument('--basecolor');a.add_argument('--orm');a.add_argument('--mask')
    a.add_argument('--report',type=Path)
    o=a.parse_args()
    if o.self_test:print(json.dumps(self_test(),ensure_ascii=False))
    else:
        if not all([o.package,o.sha,o.kind,o.basecolor,o.orm,o.report]):a.error('Missing package identity/map/report arguments')
        print(json.dumps(inspect(o.package,o.sha,o.kind,o.basecolor,o.orm,o.mask,o.report),ensure_ascii=False))
