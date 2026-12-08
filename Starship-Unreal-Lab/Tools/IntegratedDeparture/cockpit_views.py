"""Capture the final integrated K01 from unchanged player cameras, including both instrument modes."""
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration'))
import r8_capture as camera

OUT=camera.helm.OUT/'craft-r9'
NATIVE=camera.helm.OUT/'native-r9'
STATES1080=('pilot-workspace-clean','over-shoulder-clean','walk-in-clean','heels-clean',
            'port-knee-sill-clean','entry-headliner-clean','port-hand-clean','starboard-hand-clean',
            'seat-back-clean','demist-service-clean','rear-bulkhead-clean','seat-track-clean')
STATES720=('forward','departed','docked-instruments','flight-instruments','hull-top','hull-stern')
CAPTURES=[{'height':h,'state':s} for h,names in ((1080,STATES1080),(720,STATES720)) for s in names]
R10_1080=STATES1080
R10_720=('forward','departed','docked-instruments','flight-instruments')
R10_CAPTURES=[{'height':h,'state':s} for h,names in ((1080,R10_1080),(720,R10_720)) for s in names]
R11_1080=('pilot-workspace-clean','walk-in-clean','over-shoulder-clean','entry-headliner-clean','rear-bulkhead-clean',
          'rear-filter-clean','seat-back-clean','ceiling-return-clean','chart-latch-clean','headset-dock-clean',
          'overhead-shoulder-clean')
R11_CAPTURES=[{'height':h,'state':s} for h,names in ((1080,R11_1080),(720,R10_720)) for s in names]
R12_CAPTURES=[{'height':h,'state':'starboard-gaspers'} for h in (720,1080)]


def capture(before=False,r10=False,r11=False,previous_details=False,previous_ceiling=False,r12=False):
    camera.JOINTS.update({
      'starboard-gaspers':([634,128,166],[678,221.25,157],55),
      'ceiling-return-clean':([611,-32,174],[611.002,-32,374],123),
      'overhead-shoulder-clean':([593,-25,169],[657,-150,241],64),
      'rear-filter-clean':([636,0,167],[451,129,131],84),
      'chart-latch-clean':([606,-103,165],[540,-214,153],69),
      'headset-dock-clean':([606,103,165],[548,214,169],69),
      'port-hand-clean':([733,-9,163],[744,-93,110],70),
      'starboard-hand-clean':([733,9,163],[752,101,110],70),
      'seat-back-clean':([777,-8,179],[579,7,165],84),
      'rear-bulkhead-clean':([636,0,167],[451,-129,131],84),
      'seat-track-clean':([595,-62,92],[681,1,29],62)})
    frame=camera.frames
    exterior={}
    for k in ('top','stern'):
        source=LAB/f'Automation/Evidence/K01DorsalMould/raking/5a72751ad26d/{k}/capture_summary.json'
        v=camera.load(source)
        exterior['hull-'+k]=dict(name='hull-'+k,eye=v['localEye'],target=v['localAim'],fov=v['fov'],clean=True)
    def custom(names):
        result=[]
        for name in names:
            if name in ('docked-instruments','flight-instruments'):
                result.append(dict(frame(['pilot-workspace-clean'])[0],name=name,depart=name=='flight-instruments'))
            elif name in exterior: result.append(exterior[name])
            else: result.extend(frame([name]))
        return result
    camera.frames=custom
    if r12:
        stage=camera.load(camera.NORMAL.with_name('normal-r12')/'static.json')
        destination=OUT.with_name('craft-r12')/'shipping'
        for height in (1080,720):
            camera.photograph(stage,NATIVE.with_name('native-r12'),'haven',height,['starboard-gaspers'],destination)
        return
    if previous_ceiling:
        stage=camera.load(camera.NORMAL.with_name('normal-r10')/'static.json')
        return camera.photograph(stage,NATIVE.with_name('native-r10'),'haven',1080,['overhead-shoulder-clean'],
            OUT.with_name('craft-r11')/'before-ceiling')
    if previous_details:
        stage=camera.load(camera.NORMAL.with_name('normal-r10')/'static.json')
        return camera.photograph(stage,NATIVE.with_name('native-r10'),'haven',1080,
            ['chart-latch-clean','headset-dock-clean'],OUT.with_name('craft-r11')/'before-details')
    if before:
        stage=camera.load(camera.PREVIOUS/'static.json')
        originals=camera.load(camera.OUT/'before.json')
        for key in camera.JOINTS.keys()&{'entry-headliner-clean','port-knee-sill-clean'}:
            p=camera.OUT/'detail-cameras/before/haven/1080'/(key+'.png')
            originals[p.name]=dict(path=str(p),sha256=camera.digest(p))
        demist=camera.helm.OUT/'craft-r7/shipping/haven/1080/demist-service-clean.png'
        if demist.is_file():originals[demist.name]=dict(path=str(demist),sha256=camera.digest(demist))
        missing=[n for n in STATES1080 if n+'.png' not in originals]
        if missing:
            p=OUT/'before-extra'
            r=camera.photograph(stage,camera.R7,'haven',1080,missing,p)
            for key,sha in r['screenshots'].items():originals[key]=dict(path=str(p/'haven/1080'/key),sha256=sha)
        camera.write(OUT/'before.json',originals)
        return
    rev='r11' if r11 else ('r10' if r10 else 'r9')
    release=camera.NORMAL.with_name('normal-'+rev) if (r11 or r10) else camera.NORMAL
    stage=camera.load(release/'static.json')
    native=NATIVE.with_name('native-'+rev)
    evidence=OUT.with_name('craft-'+rev)
    def run(port,height,names,group):
        return camera.photograph(stage,native,port,height,names,evidence/'shipping'/group)
    run('haven',1080,R11_1080 if r11 else STATES1080,'helm')
    run('outer_hub',720,('forward','departed'),'flight')
    run('haven',720,('docked-instruments','flight-instruments'),'displays')
    if not (r10 or r11):run('haven',720,('hull-top','hull-stern'),'exterior')


def rear_filter(version):
    camera.JOINTS['rear-filter-clean']=([636,0,167],[451,129,131],84)
    original=version=='before'
    current=camera.NORMAL.with_name('normal-'+version) if version in ('r10','r11') else camera.NORMAL
    stage=camera.load((camera.PREVIOUS if original else current)/'static.json')
    native=camera.R7 if original else camera.helm.OUT/('native-'+version)
    return camera.photograph(stage,native,'haven',1080,['rear-filter-clean'],
                             camera.helm.OUT/'rear-filter'/version)


if __name__=='__main__':
    if '--rear-filter' in sys.argv:
        rear_filter(sys.argv[sys.argv.index('--rear-filter')+1])
    else:
        capture('--before' in sys.argv,'--r10' in sys.argv,'--r11' in sys.argv,
                '--previous-r11-details' in sys.argv,'--previous-r11-ceiling' in sys.argv,'--r12' in sys.argv)
