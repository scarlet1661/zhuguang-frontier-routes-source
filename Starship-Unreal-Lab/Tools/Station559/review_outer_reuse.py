"""Read-only admission of delivered WORLD04 materials for the later route stages.

The author's legacy checker writes into its package; this review does not invoke it.
This records current runtime ownership, not an authorization to replace shared meshes.
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
G = L.parent
E = L / 'Automation/Evidence/Station559'
ART = G / 'Starship-Interior/artifacts/gameplay-art'
P = ART / 'ART-WORLD-04-outer-belt-v1/candidate-material-p1'
P0 = P.parent / 'staging-p0'


def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p): return dict(path=str(p), sha256=sha(p))


def main():
    files = {}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h, n = line.split(None,1)
        n = n.lstrip('*'); path = (P/n).resolve()
        assert path.is_relative_to(P.resolve()) and path.is_file() and n not in files
        assert sha(path) == h, n
        files[n] = h
    assert set(files) == {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}-{'SHA256SUMS.txt'}
    binding, manifest = read(P/'data/bindings.json'), read(P/'manifest.json')
    assert sha(G/manifest['contract']['path']) == manifest['contract']['sha256']
    assert sha(G/manifest['base']['path']) == manifest['base']['sha256']
    assert all(manifest[x] is False for x in ('installed','unrealVerified','gpuVerified'))
    source_index = {}
    for row in binding['fbxIndex']:
        path = (P if row['fbx'].startswith('fbx/') else G)/row['fbx']
        assert sha(path) == row['sha256'], row['piece']
        source_index[row['piece']] = dict(row, resolvedPath=str(path))
    assert len(source_index) == 28
    spec = importlib.util.spec_from_file_location('outer559_fbx',P/'source/fbx_raw.py')
    f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)

    def geo(path):
        top = f.parse_fbx(str(path)); objects = f.find(top,'Objects')[0][2]
        g = f.find(objects,'Geometry')[0]
        field = lambda n,k: f.find(n[2],k)[0][1][0]
        ix = np.asarray(field(g,'PolygonVertexIndex')); vi = np.where(ix<0,-ix-1,ix)
        uv = f.find(g[2],'LayerElementUV')[0]; nm = f.find(g[2],'LayerElementNormal')[0]
        normal = np.asarray(field(nm,'Normals')).reshape(-1,3)
        normal_indices = f.find(nm[2],'NormalsIndex')
        if normal_indices: normal = normal[np.asarray(normal_indices[0][1][0])]
        if field(nm,'MappingInformationType') == b'ByVertice': normal = normal[vi]
        return dict(vertices=np.asarray(field(g,'Vertices')), indices=ix, normals=normal,
                    uv=np.asarray(field(uv,'UV')).reshape(-1,2)[np.asarray(field(uv,'UVIndex'))],
                    materialIndices=np.asarray(field(f.find(g[2],'LayerElementMaterial')[0],'Materials')),
                    materials=[m[1][1].split(b'\0')[0].decode() for m in f.find(objects,'Material')],
                    rotation=f.props70(f.find(objects,'Model')[0]).get('Lcl Rotation'),
                    unit=f.props70(f.find(top,'GlobalSettings')[0])['UnitScaleFactor'])

    geometry = []
    for path in sorted((P/'fbx').glob('*.fbx')):
        before, after = geo(P0/'fbx'/path.name), geo(path)
        for key in ('vertices','indices','materialIndices'): assert np.array_equal(before[key],after[key]),(path.name,key)
        for key in ('materials','rotation','unit'): assert before[key]==after[key],(path.name,key)
        assert np.max(np.abs(after['uv']-before['uv']/8)) < 1e-5
        normal_error = float(np.degrees(np.arccos(np.clip(np.sum(before['normals']*after['normals'],axis=1),-1,1))).max())
        assert normal_error < .1
        geometry.append(dict(name=path.stem, geometryEqual=True, uvScale=.125, normalMaximumAngleDeg=normal_error,
                             original=ref(P0/'fbx'/path.name),candidate=ref(path)))
    assert len(geometry)==4
    textures=[]
    for setname, data in binding['textureSets'].items():
        size=2048 if setname=='industrial' else 1024
        for kind in ('bc','n','orm'):
            path=P/data[kind]
            with Image.open(path) as image:
                assert image.size==(size,size) and image.mode in ('RGB','RGBA')
                if kind=='orm':assert np.asarray(image)[...,2].max()==0
            textures.append(dict(ref(path),set=setname,kind=kind,size=[size,size],sRGB=kind=='bc',
                                 compression='BC5' if kind=='n' else 'BC1',greenFlip=False))
    assert len(textures)==6
    table=read(L/'Content/World428/Data/assembly.json')
    source=read(P0/'data/assembly.json')
    station=read(L/'Content/Station434/Data/assembly.json')
    proposed={(r['site'],r['piece'],r['slot']):r['instance'] for r in binding['bindings']}
    assert len(proposed)==len(binding['bindings'])
    site_rows={site:[] for site in source['sites']}
    for row in table['pieces']:
        site,name=row['site'],Path(row['asset']).name
        active=row['asset']; notes=[]
        if row['id']=='outer_hub/006':
            active=station['shellAsset']
            notes.append('Current ConfigureStationInterior replaces the original solid shell with the window shell; use this active source.')
        asset=L/('Content/'+active.removeprefix('/Game/')+'.uasset')
        assert asset.is_file()
        slots={slot:mi for (s,n,slot),mi in proposed.items() if (s,n)==(site,name)}
        reuse=next((x for x in source['sites'][site]['reuse'] if x['id']==row['id']),None)
        if reuse:
            src=G/reuse['fbx'];assert sha(src)==reuse['fbxSha256']
            src_ref=ref(src)
            paint={'outer_hub':'MI_W04P1_HubPaint','belt_mine':'MI_W04P1_MineSteel','silent_relay':'MI_W04P1_RelayFaded'}[site]
            slots={k:paint if k=='MI_AGP006_HullPanel' else 'MI_W04P1_Frame' for k in reuse['slotsOfTheUnit'] if k in ('MI_AGP006_HullPanel','MI_AGP006_StructureDark')}
            notes.append('WORLD02 compatibility proposal only; keep all other slots and all three LODs, do not overwrite shared native mesh.')
        elif name in source_index:src_ref=dict(path=source_index[name]['resolvedPath'],sha256=source_index[name]['sha256'])
        else:
            src=P0/'fbx'/f'{name}.fbx';src_ref=ref(src);notes.append('Approach buoy excluded: retain original appearance.')
        if 'MI_W04_GreyGlass' in slots:
            del slots['MI_W04_GreyGlass']
            notes.append('Preserve current glass/lamp-face slot; opaque DarkPanel suggestion is not an automatic replacement.')
        if row['id']=='silent_relay/004':notes.append('Existing Online path also shows Relay435 restored array; original collider remains in service.')
        site_rows[site].append(dict(id=row['id'],tableAsset=row['asset'],activeAsset=active,native=ref(asset),
                                   source=src_ref,forcedLod=row['forcedLod'],originalAssembly=row,
                                   candidateSlotMapping=slots,notes=notes))
    restored=L/'Content/Relay435/Meshes/SM_W06_Relay_ArrayRestored.uasset'
    assert restored.is_file()
    result=dict(task='MAIN559',passed=True,status='Reusable source admission; no native import or installation',
                package=ref(P/'SHA256SUMS.txt'),files=len(files)+1,sourceMeshes=28,geometryChanges=geometry,
                textures=textures,instances=binding['instances'],sites=site_rows,restoredArray=ref(restored),
                runtimeSources=[ref(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'/n) for n in ('WayfarerOuterArt.cpp','WayfarerStationInterior.cpp')],
                integrationDecisions=[
                    'Stage 1 WORLD09 author task unchanged; this only prepares the already approved later three-site stages.',
                    'Read actual installed window shell for north 006, not stale World428 solid-shell row.',
                    'Apply private north replacements after industrial cloning, and after StationInterior shell assignment, or the override is lost/leaks into industrial.',
                    'Keep original query colliders for any geometry-detail variant; material/UV-only variants must prove identical geometry.',
                    'Reused WORLD02 meshes remain private per site and preserve forced LOD/other slots.',
                    'Relay restored appearance uses existing Online state; no new save field or repair transaction.',
                    'Tint metadata is sRGB; decode to linear for runtime. Metallic is a constant override because ORM.B is zero, not a multiplier of that channel.',
                    'Use existing normal-strength-aware material if suitable; otherwise a minimal private parent. Do not silently drop normalStrength or alter shared parents.',
                    'Author previews include compatibility materials beyond the 28 candidates; never claim these previews are candidate-only or game evidence.',
                    'Legacy author check writes data/check.json; only independent read-only review was run.'],
                gpuVerified=False,unrealVerified=False,installed=False,authorTaskChanged=False,personalSaveAccessed=False)
    out=E/'outer-reuse-review.json';out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(dict(passed=True,files=len(files)+1,sourceMeshes=28,uvOnly=4,textures=6,
                         instances={s:len(rows) for s,rows in site_rows.items()},nativeImported=False),ensure_ascii=False))


if __name__=='__main__':main()
