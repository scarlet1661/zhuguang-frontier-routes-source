"""Translate the existing K-01 downlight in its private isolated map overlay."""
import json
import math
import os
from pathlib import Path
import shutil
import struct

import round_lamp_position as pack
from round_lamp_spot import light_pair, zen_exports

WASH=os.environ.get("WF_BERTH_B_COLUMN_WASH")=="1"
GEOM=pack.STUDY.parent/"berth-reading-zone-b/left"/("r2" if WASH else "")
OUT=GEOM/"light"
BASE=pack.STUDY/"reference-fit/light"
TITLE='z'*49+('K01ReadingColumnWash_804_P' if WASH else 'K01ReadingColumnLight_804_P')

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    pack.OUT=OUT
    geometry=pack.read(GEOM/"geometry.json")
    original=pack.read(BASE/"placement.json")
    delta=geometry["lampOffsetCm"]
    new=[a+b for a,b in zip(original["locationUEcm"],delta,strict=True)]
    lens=geometry["lampLensShipCm"]
    assert max(abs(a-b-c) for a,b,c in zip(lens,original["lensCenterUEcm"],delta,strict=True))<1.e-9
    input_bundle=pack.read(BASE/"bundle/files.json")
    assert all(pack.digest(BASE/"bundle"/name)==sha for name,sha in input_bundle.items())
    check=pack.read(BASE/"map-diff.json")
    src=BASE/"cooked/Windows"/pack.PORT
    zen={k:next((BASE/"isolated-zen").rglob("WayfarerPlay"+k)) for k in (".uheader",".uexp")}
    assert pack.digest(zen[".uheader"])==check["candidateZenHeader"]
    assert pack.digest(zen[".uexp"])==pack.digest(src.with_suffix(".uexp"))==check["afterZenExport"]
    was=zen[".uexp"].read_bytes()
    rows=zen_exports(zen[".uheader"].read_bytes())
    owner,comp=light_pair(rows,was,b"light_part_01315__HabitatOmniLight_1335")
    assert (owner,comp)==(original["photometry"]["actorExport"],original["photometry"]["componentExport"])
    r=rows[comp]
    assert r[1]==88
    offset=r[0]+31
    assert struct.unpack_from("<3d",was,offset)==tuple(original["locationUEcm"])
    after=bytearray(was)
    struct.pack_into("<3d",after,offset,*new)
    photometry=dict(original["photometry"])
    if WASH:
        # Aim forward of vertical: the nearest wall loses its hotspot while the
        # cone grazes the lower column and reaches the head of the actual bunk.
        pitch=-65.
        power=63.5
        radius=112.
        color=[255,207,149]
        assert struct.unpack_from("<2f",was,r[0]+19)[0]==photometry["radiusCm"]
        struct.pack_into("<2f",after,r[0]+19,radius,power)
        after[r[0]+27:r[0]+31]=bytes([color[2],color[1],color[0],255])
        struct.pack_into("<3d",after,r[0]+55,pitch,90.,0.)
        photometry.update(radiusCm=radius,importedIntensity=power,sceneIntensityCd=power*.004,
            srgbColor=color,pitchYawRoll=[pitch,90.,0.],
            shipAxis=[0.,math.cos(math.radians(pitch)),math.sin(math.radians(pitch))])
    output=OUT/"cooked/Windows"
    dest=output/pack.PORT
    dest.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(src.with_suffix(".umap"),dest.with_suffix(".umap"))
    dest.with_suffix(".uexp").write_bytes(after)
    placement=dict(original,baselineUEcm=original["locationUEcm"],locationUEcm=new,lensCenterUEcm=lens,
                   photometry=photometry,fixtureGeometrySha256=pack.digest(GEOM/"geometry.json"))
    pack.write(OUT/"placement.json",placement)

    response=OUT/"map-files.txt"
    response.write_text(''.join(f'"{dest.with_suffix(ext)}" "../../../{pack.PORT.with_suffix(ext).as_posix()}"\n'
                                for ext in ('.umap','.uexp')),encoding='utf-8')
    bundle=OUT/"bundle"
    bundle.mkdir(exist_ok=True)
    toc=bundle/(TITLE+'.utoc')
    commands=OUT/'map-container.txt'
    commands.write_text(f'-Output="{toc}" -ContainerName={TITLE} -ResponseFile="{response}"\n',encoding='utf-8')
    meta=pack.COOK/'WayfarerCandidate/Metadata'
    pack.tool('iostore',pack.BUILD/'WayfarerCandidate.uproject','-CreateGlobalContainer='+str(OUT/'global.utoc'),
              '-CookedDirectory='+str(output),'-Commands='+str(commands),'-ScriptObjects='+str(meta/'scriptobjects.bin'),
              '-PackageStoreManifest='+str(meta/'packagestore.manifest'))
    pack.tool('pak',toc.with_suffix('.pak'),'-Create='+str(response))
    test=pack.extract('isolated-zen',toc)
    assert pack.digest(test['.uheader'])==check["candidateZenHeader"]
    assert test['.uexp'].read_bytes()==after
    fields=set(range(offset,offset+24))
    if WASH:
        fields.update(range(r[0]+19,r[0]+31))
        fields.update(range(r[0]+55,r[0]+79))
    differences=set(i for i,(a,b) in enumerate(zip(was,after,strict=True)) if a!=b)
    assert differences<=fields
    pack.write(OUT/"map-diff.json",dict(baseline=check["afterZenExport"],result=pack.digest(test[".uexp"]),
              header=check["candidateZenHeader"],component=comp,actor=owner,coordinateByteOffset=offset,
              changedByteCount=len(differences),modifiedSpot=photometry,
              unchangedExports=len(rows)-1,priorBundleSha256=pack.digest(BASE/"bundle/files.json")))
    pack.write(bundle/"files.json",{p.name:pack.digest(p) for p in (toc,toc.with_suffix('.ucas'),toc.with_suffix('.pak'))})

if __name__=='__main__':
    main()
