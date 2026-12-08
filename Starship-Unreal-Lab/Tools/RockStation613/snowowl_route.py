"""Run the earned, independent C03 save from Haven to the hub, the cavern and back."""
import sys
from light_probe import route_audit,private
from candidate_review import game,observe_stop_request

out=game.lab/'Automation/Evidence/RockStation614/snowowl'
seed=game.lab/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'

def edit(name,raw):
    data=route_audit(name,raw)
    if name=='WayfarerPackageAudit.cpp':return data
    s=data.decode('utf8')
    def once(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    once('static bool Departed=false','static bool Positioning=false,AtHub=false;\n    static bool Departed=false')
    once('G.Session.Dock()!=TEXT("outer_hub")||Pilot.HasVesselSeat()','G.Session.Dock()!=TEXT("haven")||!Pilot.HasVesselSeat()||!R.VesselBinding||!R.VesselBinding->IsC03()')
    once('independent hub save and K01 required','independent earned C03 at Haven required')
    once('AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92)','R.VesselPlayerRoot->GetComponentTransform().TransformPosition(FVector(830,-72,100))+FVector(0,0,92)')
    once('    if(!Departed){','''    if(!AtHub){
        if(!Positioning){
            Positioning=G.ChooseDestination(TEXT("outer_hub"))&&G.Travel();
            if(!Positioning)return End(false,TEXT("C03 positioning departure refused"));
        }else if(G.Session.Dock()==TEXT("outer_hub")){
            AtHub=true;Time=0;HubFill=Fill->GetRelativeRotation().Quaternion();
        }
        return {};
    }
    if(!Departed){''')
    once('        Pilot.SetExternal(true);','''        if(Frame<3){
            Pilot.SetExternal(false);PC->SetControlRotation(R.VesselPlayerRoot->GetComponentRotation());
            Sync();PC->PlayerCameraManager->UpdateCamera(0);Settle=1;return {};
        }
        Pilot.SetExternal(true);''')
    once('{"rotation",Rot.ToString()}', '{"seated",Pilot.Seated},{"external",Pilot.External},{"c03",R.VesselBinding->IsC03()},{"rotation",Rot.ToString()}')
    once('{"samples",Images},{"track",Track}', '{"positionedAtNorthHub",AtHub},{"samples",Images},{"track",Track}')
    once('returned to hub; original fill checked','snowowl returned to hub; original fill checked')
    return s.encode('utf8')

def build():
    sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
    import flight_audit as b
    b.OUT=out/'build';b.OUT.mkdir(exist_ok=True,parents=True)
    assert not (b.OUT/'build.json').exists()
    b.build(prepare=lambda:None,audit=private/'WayfarerPatch323Audit.inl',edit_names={'WayfarerCavern613Audit.inl','WayfarerPackageAudit.cpp'},
            edit_source=edit,marker='snowowl returned to hub')

def capture():
    binary=out/'build'/game.exe.name
    assert game.digest(binary)==game.read(out/'build/build.json')['sha']
    fleet=game.read(seed)['economy']['fleet']
    assert fleet['ships'][fleet['active']]['model']=='snowowl_c03' and game.read(seed)['flight']['dock']=='haven'
    game.capture('Cavern613',binary=binary,folder=out/'720',bundle_dir=out.parent/'surface/photo/bundle',height=720,seed=seed)

def review():
    from PIL import Image
    d=out/'720'
    report=game.read(d/'phase-108.json')
    route=report['presentationMetrics'];receipt=game.read(d/'captures.json')
    assert report['passed'] and route['passed'] and route['positionedAtNorthHub'] and route['arrived'] and route['outboundStarted']
    assert route['reason']=='snowowl returned to hub; original fill checked'
    assert not any(report[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    assert [s['file'] for s in route['samples']]==['approach-far.png','approach-near.png','mouth.png','berth-wide.png']
    for index,s in enumerate(route['samples']):
        assert s['c03'] and s['seated'] and s['external']==(index==3)
        assert s['fillRot']==s['sunRot'] and game.digest(d/s['file'])==receipt['images'][s['file']]
        with Image.open(d/s['file']) as im:assert im.size==(1280,720)
    game.write(out/'review.json',dict(route=['haven','outer_hub','belt_mine','outer_hub'],ship='snowowl_c03',resolution=[1280,720],
        seedSHA=game.digest(seed),startPort=game.read(seed)['flight']['dock'],observer=receipt['clientSha256'],
        reportSHA=game.digest(d/'phase-108.json'),views=receipt['images'],hullCm=[route['hullMin'],route['hullMax']],
        cameras=['cockpit','cockpit','cockpit','external'],returnedToHub=True,restoredHubLighting=True,installed=False,
        scope='Real isolated C03 save, packaged flight/seat/control/collision with automated actions. The observer places the character at the seat.'))

if __name__=='__main__':
    observe_stop_request()
    {'build':build,'capture':capture,'review':review}[sys.argv[1]]()
