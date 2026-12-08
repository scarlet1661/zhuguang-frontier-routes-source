"""New revision wrappers; previous evidence/tools stay intact."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];here=Path(__file__).parent
for name in ('release.py','capture.py','finish.py','editor.py'):
    s=(LAB/'Tools/Quantum441'/name).read_text('utf-8-sig')
    s=s.replace("normal-r2","normal-r3").replace("terminal-r2","terminal-r3").replace('Playable-441-r2','Playable-441-r3')
    if name=='release.py':
        s=s.replace("normal-r1/cpu.json","normal-r2/cpu.json").replace('visual-r2','visual-r3').replace('normal-r1/rapid1080','normal-r2/rapid1080')
        s=s.replace('from Quantum441.capture','from Quantum441R3.capture').replace("('Quantum439','Quantum441')","('Quantum439','Quantum441','Quantum441R3')")
        s=s.replace("R2 fixes only presentation: braking is not manual, mode changes bypass the 10Hz numeric throttle, high speeds use km/s, certified quantum inside a body does not invalidate the entire visual scene.","R3 hides only local exterior/terrain visibility and atmosphere while certified quantum phases matter; analytical bodies do not invalidate the entire sky from inside. Collision/query/navigation unchanged. R2 corrected instrument modes but its surface view was rejected.")
    s=s.replace("visual-observations.json","visual-observations-r3.json")
    p=here/name;assert not p.exists();p.write_bytes(s.encode())
p=LAB/'Tools/Session370/capture.py';s=p.read_text('utf-8-sig');a="(LAB/'Automation/Evidence/Quantum441/normal-r2').resolve(): (441, 'Quantum441'),";assert s.count(a)==1
s=s.replace(a,a+"\n            (LAB/'Automation/Evidence/Quantum441/normal-r3').resolve(): (441, 'Quantum441'),")
a="expected_terminal = 'terminal-r2' if";assert s.count(a)==1
s=s.replace(a,"expected_terminal = 'terminal-r3' if normal_version==441 and Path(normal).name=='normal-r3' else 'terminal-r2' if")
a="if normal is not None and version==441 and Path(normal).name=='normal-r2': revision='-r2'";assert s.count(a)==1
s=s.replace(a,a+"\n    if normal is not None and version==441 and Path(normal).name=='normal-r3': revision='-r3'")
p.write_bytes(s.replace('\r\n','\n').replace('\n','\r\n').encode())
print('R3 wrappers and exact capture allowlist prepared.')
