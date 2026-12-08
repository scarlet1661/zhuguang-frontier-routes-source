"""Stage approved native mesh replacements over the captured R13 client."""
from pathlib import Path
import stage as base
from stage_r13 import make_plan,RETIRED


def stage():
    art=base.helm.OUT
    source=base.load(art/'craft-r14/assembly.json')
    native=art/'native-r14'
    before=base.load(base.OUT/'normal-r13/static.json')
    old_path=Path(before['root'])
    original=base.load(old_path/base.CONFIG)
    new=base.load(native/'cooked.json')
    checked=base.load(native/'reimport-verified.json')
    fit=base.load(native/'installed-fit.json')
    original_cook=base.load(art/'native-r13/cooked.json')
    if (not checked['passed'] or checked['edits']!=source['changes'] or checked['source']!=new['source']
      or new['source']!=source['sha256'] or base.digest(Path(source['source']))!=source['sha256']
      or new['modules']!=len(original['modules']) or checked['originalGeometry']!=original_cook['glbSHA256']
      or source['baseSourceSHA256']!=original_cook['source'] or checked['geometry']!=fit['compiledSourceGLB']
      or fit['compiledSourceGLB']!=new['glbSHA256'] or fit['intersections'] or min(fit['closestDoorSweptBoundsCm'].values())<=0
      or set(fit['addedParts'])!={v['object'] for v in source['changes'] if v['action']!='remove'}):
        raise ValueError('Unverified fixed geometry')
    base.helm.NATIVE=native
    selected=make_plan(base.helm)
    changed={r['module'] for r in source['changes']}
    if (dict(selected,modules=original['modules'])!=original or len(selected['modules'])!=len(original['modules'])
      or selected['retire'][-len(RETIRED):]!=RETIRED
      or any(b!=({**a,'triangles':b['triangles']} if a['name'] in changed else a)
             for a,b in zip(original['modules'],selected['modules']))):
        raise ValueError('Changed retained hardware, mounting, displays, or other module bindings')
    manifest=native/'shipping-flightdeck.json'
    base.helm.write(manifest,selected)
    files={base.CONFIG:(manifest,base.digest(manifest))}
    for name,r in new['patch'].items():
        files['WayfarerCandidate/Content/Paks/'+name]=(native/'cooked_patch'/name,r['sha256'])
    if len(files)!=4 or not files.keys()<=before['hashes'].keys():raise ValueError('Unexpected client package names')
    dest=base.LAB/'Builds/Wayfarer-Playable-1010/Windows'
    hashes={}
    for key,previous in before['hashes'].items():
        src,sha=files.get(key,(old_path/key,previous))
        base.staged_link(src,dest/key,sha);hashes[key]=sha
    base.write(base.OUT/'normal-r14/static.json',dict(before,version=1010,root=str(dest),exe=str(dest/base.EXE),launcher=str(dest/'逐光.exe'),hashes=hashes))
    print('R14 ordinary build: verified',len(hashes),'files;',len(changed),'reimported native modules')


if __name__=='__main__':stage()
