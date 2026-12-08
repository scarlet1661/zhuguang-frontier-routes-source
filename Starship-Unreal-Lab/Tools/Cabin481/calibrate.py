"""One bounded photometric correction; reuse the exact compiled comparison client."""
import sys, shutil, os, ctypes
from pathlib import Path
sys.dont_write_bytecode=True
import capture as c
E=c.LAB/'Automation/Evidence/Cabin481'
old=E/'visual-r1'; c.OUT=E/'visual-r2'
def prepare():
    assert not (c.OUT/c.INPUT_FILE).exists()
    bpath=c.LAB/'Tools/Cabin481/candidate/bindings.json'
    original=c.read(old/'shipping/720/c03-lights481.json')
    assert c.read(bpath)==original
    changed=[]
    for row in original['scene']['lights']:
        if row['id'].startswith('aisle_') or row['id'].startswith('cooling_'):
            before=row['sourceIntensity'];row['sourceIntensity']*=4
            changed.append(dict(id=row['id'],before=before,after=row['sourceIntensity']))
    assert len(changed)==7
    c.write(bpath,original)
    overlay=c.LAB/'Tools/Cabin481/overlay.json';o=c.read(overlay);o['bindingCandidate']=c.sha(bpath);c.write(overlay,o)
    c.write(c.OUT/'calibration.json',dict(reason='P8 aisle floor loses readable surface under the source K01 photometry in the taller C03 cabin.',
        changes=changed,unchanged=['positions','directions','range','shadow','cockpit','entry','stair','exposure','materials'],
        nativeReuse=str(E/'native-current.json'),nativeLimit='Prior native photometry is baseline; changed intensities checked in the actual captured component data.',
        baselineImages=str(old/'shipping/720/originals.json')))
    c.OUT.mkdir(parents=True,exist_ok=True)
    shutil.copy2(old/'comparison.json',c.OUT/'comparison.json')
    q=c.OUT/c.BUILD_DIR;q.mkdir()
    shutil.copy2(old/c.BUILD_DIR/'build.json',q/'build.json')
    os.link(old/c.BUILD_DIR/c.EXE.name,q/c.EXE.name)
    c.write(c.OUT/c.INPUT_FILE,c.inputs())
    c.write(c.OUT/'build-reuse.json',dict(exeSHA256=c.sha(q/c.EXE.name),fromPath=str(old),reason='Only synthetic binding photometry changed, compiled source identical.'))
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='capture':print(c.capture(int(sys.argv[2])))
    else:raise SystemExit('prepare|capture 720|1080')
