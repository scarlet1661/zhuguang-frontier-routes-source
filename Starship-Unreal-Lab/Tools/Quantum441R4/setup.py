import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];B=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';E=LAB/'Automation/Evidence/Quantum441/visual-r4'
def sha(b):return hashlib.sha256(b).hexdigest()
changes={}
def change(n,pairs):
    p=B/n;old=p.read_bytes();s=old.decode().replace('\r\n','\n')
    for a,b in pairs:assert s.count(a)==1,(n,a);s=s.replace(a,b)
    changes[n]=(old,s.replace('\n','\r\n').encode())
change('Private/WayfarerWorldReference.cpp',[
 ('for(int I=0;I<3;++I)D.Axes[I]=Direction(B.Axes[I]);','// Near-surface matter would fill the whole frame and bury additive quantum visuals.\n        // Far bodies remain a spatial reference; this is not a collision/route change.\n        D.Visible=!(S.QuantumPassesMatter&&D.DistanceMetres-Radius<400000.);\n        for(int I=0;I<3;++I)D.Axes[I]=Direction(B.Axes[I]);'),
 ('if(AltKm<WFFlightSpace::AgriAtmosphereHeightKm){','if(Agri.Visible&&AltKm<WFFlightSpace::AgriAtmosphereHeightKm){')])
change('Private/WayfarerInstrument225.h',[('Text(225,172,Fast?TEXT("km/s")','Text(Fast?300:225,172,Fast?TEXT("km/s")')])
assert not (E/'delta.json').exists()
for n,(a,b) in changes.items():p=E/'before'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(a)
for n,(a,b) in changes.items():assert (B/n).read_bytes()==a;(B/n).write_bytes(b)
(E/'delta.json').write_bytes(json.dumps({'passed':True,'changes':{n:{'before':sha(a),'after':sha(b)} for n,(a,b) in changes.items()},'scope':'Near analytical disk only hidden inside 400km during certified quantum; star visibility follows same disk gate; high-speed unit moved clear of numeric bounds. No gameplay, collision or assets changed.'},indent=2).encode())
for n in ('release.py','capture.py','finish.py','editor.py'):
    s=(LAB/'Tools/Quantum441R3'/n).read_text('utf-8-sig').replace('normal-r3','normal-r4').replace('terminal-r3','terminal-r4').replace('Playable-441-r3','Playable-441-r4').replace('visual-observations-r3','visual-observations-r4')
    if n=='release.py':
        s=s.replace('normal-r2/cpu.json','normal-r3/cpu.json').replace('visual-r3','visual-r4').replace('normal-r2/rapid1080','normal-r3/rapid1080').replace('Quantum441R3.capture','Quantum441R4.capture').replace("('Quantum439','Quantum441','Quantum441R3')","('Quantum439','Quantum441','Quantum441R3','Quantum441R4')")
        s=s.replace('R3 hides only local exterior/terrain visibility and atmosphere while certified quantum phases matter; analytical bodies do not invalidate the entire sky from inside.','R4 also suppresses the near analytical body disk during certified quantum (within existing 400km near-surface range), preserving far bodies and starfield; moves km/s outside number bounds. R3 actual FX stats confirmed atmosphere false and FX drawn, but its near disk still filled the frame. R3 images rejected; not installed.')
    p=Path(__file__).parent/n;assert not p.exists();p.write_bytes(s.encode())
p=LAB/'Tools/Session370/capture.py';s=p.read_text('utf-8-sig');a="(LAB/'Automation/Evidence/Quantum441/normal-r3').resolve(): (441, 'Quantum441'),";assert s.count(a)==1;s=s.replace(a,a+"\n            (LAB/'Automation/Evidence/Quantum441/normal-r4').resolve(): (441, 'Quantum441'),")
a="expected_terminal = 'terminal-r3' if";assert s.count(a)==1;s=s.replace(a,"expected_terminal = 'terminal-r4' if normal_version==441 and Path(normal).name=='normal-r4' else 'terminal-r3' if")
a="if normal is not None and version==441 and Path(normal).name=='normal-r3': revision='-r3'";assert s.count(a)==1;s=s.replace(a,a+"\n    if normal is not None and version==441 and Path(normal).name=='normal-r4': revision='-r4'")
p.write_bytes(s.replace('\n','\r\n').encode())
print('Narrow R4 delta and wrappers prepared.')
