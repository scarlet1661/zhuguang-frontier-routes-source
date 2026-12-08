"""Prepare only the P8 pair using the already diagnosed static comparison driver."""
from pathlib import Path
import hashlib, json

T=Path(__file__).parent
L=T.parents[1]
E=L/'Automation/Evidence/Materials480/interior'
assert not E.exists()
E.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())

s=(T/'capture.py').read_text('utf8')
s=s.replace("OUT = LAB / 'Automation/Evidence/Materials480'", "OUT = LAB / 'Automation/Evidence/Materials480/interior'")
s=s.replace('Vessel471','Vessel472').replace('Inspection471','Inspection472')
s=s.replace('e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9','a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b')
s=s.replace("['front-before','front-after','rear-before','rear-after','door-before','door-after']", "['aisle-before','aisle-after','cockpit-before','cockpit-after']")
s=s.replace("Tools/Materials480/visual.inl", "Tools/Materials480/interior.inl")
s=s.replace("p['captureBudgetPerResolution']==6", "p['captureBudgetPerResolution']==4")
s=s.replace('for i in (0,2,4):','for i in (0,2):').replace("len(after['bindings'])==3", "len(after['bindings'])==4")
(T/'capture_interior.py').write_bytes(s.encode())

s=(T/'visual-r1.inl').read_text('utf8')
a=s.index(' const FPair Pairs[]=');b=s.index(' struct FPart {',a)
pairs=[]
for name,folder in [('SM_C03_Deck','Inspection452/C03P0'),('SM_C03_Interior','Inspection461/C03Liner'),('SM_C03_Cooling_A','Inspection452/C03P0'),('SM_C03_Cooling_B','Inspection452/C03P0')]:
    pairs.append('{TEXT("/Game/Wayfarer/'+folder+'/'+name+'.'+name+'"),TEXT("/Game/Wayfarer/Inspection472/C03Interior/Meshes/'+name+'.'+name+'")}')
s=s[:a]+' const FPair Pairs[]={'+','.join(pairs)+'};\n'+''' struct FView {const TCHAR* Name;FVector Eye,Target;float Fov;bool Candidate;};
 const FView Views[]={
 {TEXT("aisle-before"),FVector(70,200,140),FVector(-400,290,45),76.f,false},
 {TEXT("aisle-after"),FVector(70,200,140),FVector(-400,290,45),76.f,true},
 {TEXT("cockpit-before"),FVector(842,0,220),FVector(1842,0,220),76.f,false},
 {TEXT("cockpit-after"),FVector(842,0,220),FVector(1842,0,220),76.f,true}};
'''+s[b:]
s=s.replace('Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);','Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);')
old='''     for(int J=0;J<A.Num();++J)
      if(!Need(B[J].MaterialSlotName==A[J].MaterialSlotName&&B[J].MaterialInterface&&B[J].MaterialInterface->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection471/")),TEXT("P7 private material and original slot")))return Finish(false);'''
new='''     for(int J=0;J<A.Num();++J){
      const bool Screen=M->GetName()==TEXT("SM_C03_Interior")&&A[J].MaterialSlotName==FName(TEXT("mat_0003"));
      const bool Bound=B[J].MaterialInterface&&(Screen
       ?B[J].MaterialInterface==A[J].MaterialInterface
       :B[J].MaterialInterface->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection472/")));
      if(!Need(B[J].MaterialSlotName==A[J].MaterialSlotName&&Bound,TEXT("P8 private surfaces and unchanged shared screen slot")))return Finish(false);
     }'''
assert old in s
s=s.replace(old,new).replace('P7 unchanged','P8 unchanged')
a=s.index(' // Existing orbit collision rule');b=s.index(' if(!Applied)',a)
s=s[:a]+' // Fixed cabin eyes are the authored standing/seated locations; no external orbit sweep.\n'+s[b:]
(T/'interior.inl').write_bytes(s.encode())

r=json.loads((E.parent/'r1/comparison.json').read_bytes())
r.update(candidateManifestSha256='a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b',
    fixtureSha256=sha(T/'interior.inl'),nativeReceiptSha256=sha(L/'Automation/Evidence/Vessel472/native-r2/assets.json'),
    nativeFiles=json.loads((L/'Automation/Evidence/Vessel472/native-r2/assets.json').read_bytes())['assets'],
    frames=[dict(name=v+'-'+state,candidate=state=='after',view=v) for v in ('aisle','cockpit') for state in ('before','after')],
    views=dict(aisle=[[70,200,140],[-400,290,45]],cockpit=[[842,0,220],[1842,0,220]]),captureBudgetPerResolution=4,
    reason='P8 only: actual cabin lights/exposure; protected shared instrument material unchanged; native/cook receipts reused.')
write(E/'comparison.json',r)

s=(T/'retry.py').read_text('utf8').replace('import capture as c','import capture_interior as c')
s=s.replace("c.OUT=c.OUT/'r1'\nc.PROBE=L/'Tools/Materials480/visual-r1.inl'",'')
s=s.replace("prior=c.read(c.OUT.parent/'shipping/build.json')", "prior=c.read(c.OUT.parent/'r1/shipping/build.json')")
s=s.replace("if sys.argv[1]=='prepare':prepare()\nelif sys.argv[1]=='build':build()", "if sys.argv[1]=='build':build()")
(T/'interior.py').write_bytes(s.encode())
print('P8 comparison prepared: four images per resolution, unchanged screen binding.')
