"""Bounded reuse of the ordinary-client asset comparison lane."""
from pathlib import Path
import ast
from prepare import L,E,read,write,sha
D=Path(__file__).parent;old=L/'Tools/ServiceTools598'
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def adapt(n):
    return (old/n).read_text('utf8').replace('ServiceTools598','Cockpit600').replace('serviceTools598','cockpit600').replace('WFServiceTools598','WFCockpit600').replace('Inspection598/ServiceTools','Inspection600/Cockpit').replace('MI_K0103_ToolSteel','MI_K01_EquipA')
def save(n,s):
    p=D/n;assert not p.exists(),n
    if p.suffix=='.py':ast.parse(s)
    p.write_bytes(s.encode())
s=adapt('observer.inl').replace('ServiceToolsBasis598','CockpitBasis600').replace('Parts.Num()==12','Parts.Num()==18').replace('exact 12 visual replacements','exact 18 visual replacements')
a='''  {TEXT("rear-before"),{-780,0,168},{-952,0,140},false},
  {TEXT("rear-after"),{-780,0,168},{-952,0,140},true},
  {TEXT("board-before"),{-760,0,168},{-865,-204,120},false},
  {TEXT("board-after"),{-760,0,168},{-865,-204,120},true}};'''
b='''  {TEXT("front-before"),{725,0,187},{1000,0,187},false},
  {TEXT("front-after"),{725,0,187},{1000,0,187},true},
  {TEXT("centre-before"),{725,0,187},{846,0,94},false},
  {TEXT("centre-after"),{725,0,187},{846,0,94},true},
  {TEXT("left-before"),{725,0,187},{843,-128,127},false},
  {TEXT("left-after"),{725,0,187},{843,-128,127},true}};'''
s=rep(s,a,b)
s=rep(s,'  R.Stations->UpdateFlightSpace(G);R.UpdateFlightVisuals(0);','''  G.ClosePanel();Pilot.SetExternal(false);
  Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
  Pilot.ToggleSeat();if(!Need(Pilot.Seated,TEXT("cockpit600 actual installed seat")))return Finish(false);
  G.SetPresentationView(false,true);R.RefreshInput();
  R.Stations->UpdateFlightSpace(G);R.UpdateFlightVisuals(0);
  if(R.Cabin)R.Cabin->Apply(G,0,R.VesselBoardingExtension());''')
s=s.replace('G.SetPresentationView(false,false);','G.SetPresentationView(false,true);')
s=rep(s,' static Map Loaded;',' static Map Screens=Make({}),Loaded;')
s=rep(s,'  ActionsDone=true;','''  Screens=R.Cabin?R.Cabin->AuditScreenLayouts():Make({});
  if(!Need(B(Screens,"passed"),TEXT("cockpit600 current screen layouts valid")))return Finish(false);
  ActionsDone=true;''')
s=rep(s,' if(++Warm<90)return {};',''' if(R.Cabin)R.Cabin->Apply(G,0,R.VesselBoardingExtension());
 if(!Need(R.Cabin&&Equal(V(Screens).Data,V(R.Cabin->AuditScreenLayouts()).Data),TEXT("cockpit600 eight screen texts and layouts unchanged")))return Finish(false);
 if(++Warm<90)return {};''')
s=s.replace('{"normalEntry",Started},{"parts",Bindings}','{"normalEntry",Started},{"seated",Pilot.Seated},{"screens",Screens},{"parts",Bindings}')
save('observer.inl',s)
s=adapt('check_frames.py').replace("STATES=['rear-before','rear-after','board-before','board-after']","STATES=['front-before','front-after','centre-before','centre-after','left-before','left-after']").replace('==12','==18').replace('in (0,2):','in (0,2,4):')
s=rep(s,"    assert p['otherAssetsUnchanged']", "    assert p['seated'] and p['screens']['passed'] and p['screens']['count']==8\n    assert p['otherAssetsUnchanged']")
save('check_frames.py',s)
s=adapt('prepare_release.py').replace('MAIN598','MAIN600').replace('version>=598','version>=600').replace("==15","==22").replace('12 static service tool parts','18 static cockpit shell parts')
s=s.replace('baseVersion")==598','baseVersion")==600').replace('if version==598:return','if version==600:return').replace('(598,"Cockpit600")','(600,"Cockpit600")')
s=s.replace("a='        if phase==108 and r.get(\"baseVersion\")==594:'","a='        if phase==108 and r.get(\"baseVersion\")==598:'").replace('elif phase==108 and r.get("baseVersion")==594:', 'elif phase==108 and r.get("baseVersion")==598:')
s=s.replace("'580,581,582,584,586,588,589,591,592,594) else {125','580,581,582,584,586,588,589,591,592,594,598) else {125'","'580,581,582,584,586,588,589,591,592,594,598) else {125','580,581,582,584,586,588,589,591,592,594,598,600) else {125'")
s=s.replace("baseline='Automation/Evidence/Workbay594/normal/static.json'","baseline='Automation/Evidence/ServiceTools598/normal/static.json'").replace('surfaces=2','surfaces=3').replace('desktop=594','desktop=598')
start=s.index("scope_review='");end=s.index("')\nassert not q",start)
s=s[:start]+"scope_review='Existing DETAIL02 P1/P2 eighteen static visual parts. MAIN203/206 immutable CPU evidence reused by SHA;72 current native source/candidate readbacks pass.22 private assets:18 meshes,3 atlas textures,1 MI. No screen,console,glass,collision,gameplay or lighting changes. Actual seat front/down/left views,720 benefit gate then1080. Old distance-LOD failed test not claimed passed. MAIN599 current neighbor/AO map remains a release prerequisite.'"+s[end+1:]
save('prepare_release.py',s)
save('capture.py',adapt('capture.py'))
save('install_assets.py',adapt('install_assets.py').replace('fifteen','twenty-two').replace('==15','==22').replace('these15','these22').replace('Installed15','Installed22'))
s=adapt('release.py').replace('normal598','normal600').replace('Playable-598','Playable-600').replace('r.build(598)','r.build(600)').replace('Workbay594/normal/installed.json','ServiceTools598/normal/installed.json').replace('==594','==598').replace('c.install(594,598)','c.install(598,600)');save('release.py',s)
cpu=read(E/'cpu.json')
write(E/'contacts.json',dict(passed=True,method='Reused immutable MAIN203/206 geometry and 231 screen rays per display per LOD; source original hashes and transforms identical today.',reused=cpu['reusedChecks'],limits='Current neighboring runtime meshes and AO compatibility await MAIN599 mapping. No release until this is resolved; ordinary captures also preserve all other mesh bindings and eight screen layouts.'))
print('Ordinary cockpit lane prepared; no source mutation yet.')
