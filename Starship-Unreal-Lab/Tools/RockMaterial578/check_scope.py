"""MAIN578 FBX change boundary. No import, render, package writes or visual verdict.

Reuse the byte-preserving MAIN577 comparison, adding cut-face corner protection.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockMaterial578'
P = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1'
CONTRACT = L / 'Docs/ArtContracts/ART-WORLD-14-rock-material-main578.json'


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path, data): path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode())


def load():
    contract = json.loads(CONTRACT.read_bytes())
    baseline = json.loads(Path(contract['geometry']['path']).read_bytes())
    assert digest(Path(contract['geometry']['path'])) == contract['geometry']['sha256']
    source = Path(baseline['source']['path'])
    parser = Path(baseline['parser']['path'])
    assert digest(source) == baseline['source']['sha256']
    assert digest(parser) == baseline['parser']['sha256']
    spec = importlib.util.spec_from_file_location('rock_scope578_fbx', parser)
    f = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(f)
    return f, f.read(source), baseline


def geometry(doc):
    return next(n for n in doc['top'] if n.name == 'Objects').one('Geometry')


def check(f, old, new):
    assert old['version'] == new['version'] and old['footId'] == new['footId'], 'FBX header/footer identity changed'
    assert len(old['top']) == len(new['top']), 'FBX root structure changed'
    permitted = {('LayerElementUV', 'UV0', 'UV'), ('LayerElementUV', 'UV0', 'UVIndex'),
                 ('LayerElementTangent', 'UV0', 'Tangents'), ('LayerElementBinormal', 'UV0', 'Binormals')}
    changes = []

    def compare(a, b, layer=None, path=''):
        at = path + '/' + a.name
        assert a.name == b.name and len(a.kids) == len(b.kids) and a.sentinel == b.sentinel, ('structure', at)
        if a.name.startswith('LayerElement'):
            labels = a.find('Name')
            layer = (a.name, f.value(labels[0].props[0]).decode() if labels else '')
        if a.props != b.props:
            key = (*layer, a.name) if layer else ('', '', a.name)
            assert key in permitted, ('forbidden field', at, key)
            changes.append(at)
        for i, (x, y) in enumerate(zip(a.kids, b.kids)):
            compare(x, y, layer, at+f'[{i}]')

    for a, b in zip(old['top'], new['top']): compare(a, b)
    a, b = geometry(old), geometry(new)
    array = lambda n, name: f.value(n.one(name).props[0])
    slots = array(a.one('LayerElementMaterial'), 'Materials')
    assert len(slots) == 9920
    cut_corners = np.repeat(slots == 1, 3)
    results = {}
    for kind, values, width, index in [('LayerElementUV','UV',2,'UVIndex'),
                                      ('LayerElementTangent','Tangents',3,None),
                                      ('LayerElementBinormal','Binormals',3,None)]:
        la, lb = a.one(kind), b.one(kind)
        va, vb = array(la, values).reshape(-1,width), array(lb, values).reshape(-1,width)
        if index:
            ia, ib = array(la, index), array(lb, index)
            assert len(ib) == len(ia) and ib.min() >= 0 and ib.max() < len(vb), 'UV index range'
            va, vb = va[ia], vb[ib]
        assert va.shape == vb.shape == (9920*3,width), ('corner shape',kind)
        assert np.isfinite(vb).all(), ('nonfinite',kind)
        assert np.array_equal(va[cut_corners],vb[cut_corners]), ('cut-face corners changed',kind)
        moved = np.any(va != vb, axis=1)
        if kind != 'LayerElementUV' and moved.any():
            assert np.all(np.linalg.norm(vb[moved],axis=1) > 1e-8), ('new zero basis',kind)
        results[values] = dict(changedCorners=int(moved.sum()),
                              changedFaces=int(np.any(moved.reshape(-1,3),axis=1).sum()),
                              protectedCutCorners=int(cut_corners.sum()))
    return dict(scopePassed=True, changedProperties=changes, corners=results,
                geometryNormalsSlotsMetadataExact=True, cutUVAndTangentBasisExact=True,
                triangles=9920, installed=False, unrealVerified=False, gpuVerified=False,
                notCovered=['Package identity/texture/shader recipe validation',
                            'Native import/mip/seam response', 'Normal-distance visual benefit'])


def probes(f, source):
    # No test files or source mutations. Clone the parsed immutable source tree.
    def fresh(): return dict(source, top=[f.clone(n) for n in source['top']])
    array = lambda n, name: f.value(n.one(name).props[0])
    def move_uv(doc, slot):
        g = geometry(doc)
        first = int(np.flatnonzero(array(g.one('LayerElementMaterial'),'Materials') == slot)[0])*3
        layer = g.one('LayerElementUV')
        uv, ids = array(layer,'UV').reshape(-1,2), array(layer,'UVIndex')
        added = uv[ids[first:first+3]].copy()+[.125,0]
        ids[first:first+3] = np.arange(len(uv),len(uv)+3)
        layer.one('UV').props[0] = f.array('d',np.concatenate([uv,added]).ravel())
        layer.one('UVIndex').props[0] = f.array('i',ids)
    def move_vertex(doc):
        n=geometry(doc).one('Vertices');v=f.value(n.props[0]);v[0]+=.01;n.props[0]=f.array('d',v)
    def change_slot(doc):
        n=geometry(doc).one('LayerElementMaterial').one('Materials');v=f.value(n.props[0]);v[0]=1-v[0];n.props[0]=f.array('i',v)
    def change_cut_basis(doc):
        g=geometry(doc);at=int(np.flatnonzero(array(g.one('LayerElementMaterial'),'Materials')==1)[0])*9
        n=g.one('LayerElementTangent').one('Tangents');v=f.value(n.props[0]);v[at]+=.1;n.props[0]=f.array('d',v)
    outcomes=[]
    for name, mutation, expected in [
        ('natural-face-only-UV-translation',lambda d:move_uv(d,0),None),
        ('vertex-drift-0.01cm',move_vertex,'forbidden field'),
        ('cut-face-UV-drift',lambda d:move_uv(d,1),'cut-face corners changed'),
        ('slot-ownership-drift',change_slot,'forbidden field'),
        ('cut-face-tangent-drift',change_cut_basis,'cut-face corners changed')]:
        candidate=fresh();mutation(candidate)
        try:
            result=check(f,source,candidate)
        except AssertionError as error:
            assert expected and expected in str(error), (name,'unexpected failure',str(error))
            outcomes.append(dict(name=name,rejected=True,reason=str(error)))
        else:
            assert expected is None, (name,'mutation was accepted')
            assert result['corners']['UV']['changedCorners']==3
            outcomes.append(dict(name=name,accepted=True,changedNaturalCorners=3))
    return dict(passed=True,probes=outcomes,kind='Checker calibration only; not an author candidate acceptance',
                sourceFilesWritten=False,gameChanged=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--candidate',type=Path);g.add_argument('--self-test',action='store_true')
    p.add_argument('--report',type=Path,required=True)
    args=p.parse_args()
    report=args.report.resolve()
    assert report.is_relative_to(E.resolve()), 'Report must stay in engineering RockMaterial578 evidence'
    assert not report.exists(), 'Use a new report path; keep prior evidence'
    f,old,baseline=load()
    if args.self_test:
        result=probes(f,old)
    else:
        path=args.candidate.resolve()
        assert path.is_relative_to(P.resolve()) and path.suffix.lower()=='.fbx', 'Only this task author tree may be read'
        assert any(part.startswith('candidate-material-rebuild-') for part in path.parts), 'Not a frozen rebuild candidate'
        result=check(f,old,f.read(path))
        result['candidate']=dict(path=str(path),sha256=digest(path))
    result.update(source=baseline['source'],contract=dict(path=str(CONTRACT),sha256=digest(CONTRACT)),
                  tool=dict(path=str(Path(__file__).resolve()),sha256=digest(Path(__file__))))
    write(report,result)
    print(json.dumps({k:result[k] for k in ('passed','scopePassed','triangles') if k in result},ensure_ascii=False))


if __name__=='__main__':main()
