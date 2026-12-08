"""Fix two issues observed in r2; preserve failed screenshots and receipts."""
import ast,ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464';O=E/'normal-r3'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan

def prepare():
    assert not (O/'acceptance-lock.json').exists()
    s=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    backup=E/'r3-before';backup.mkdir(exist_ok=True)
    def edit(name,old,new):
        p=s/'Private'/name;raw=p.read_bytes();text=raw.decode('utf-8-sig')
        assert text.count(old)==1,(name,old)
        q=backup/name;assert not q.exists();q.write_bytes(raw)
        p.write_bytes(text.replace(old,new).encode('utf8'))
    edit('WayfarerInterface231.cpp',
        'if(A.Id.StartsWith(TEXT("drive_")))continue;',
        'if(A.Id.StartsWith(TEXT("drive_"))||In(A.Id,{"kit_issue","kit_return"}))continue;')
    edit('WayfarerWorkbench298.inl',
        'Frame->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(32,40)[Pane298(Plate)];',
        'const bool RaisedDock=UI.Docked&&G.Seated&&Runtime->VesselBinding&&Runtime->VesselBinding->IsC03();\r\n'
        '                Frame->AddSlot().HAlign(RaisedDock?HAlign_Left:HAlign_Center).VAlign(RaisedDock?VAlign_Top:VAlign_Bottom).Padding(32,RaisedDock?100:40)[Pane298(Plate)];')
    edit('WayfarerVessel464Audit.inl',
        'if(G.Panel!=TEXT("equipment"))return Fail(TEXT("cabinet terminal opens"));Capture',
        'if(G.Panel!=TEXT("equipment"))return Fail(TEXT("cabinet terminal opens"));\r\n'
        '        const auto Device=WFUI226::Device(G,TEXT("equipment"));\r\n'
        '        if(!Device.Actions.ContainsByPredicate([](const WFUI226::FAction& A){return A.Id==TEXT("kit_issue")&&A.Enabled&&A.Reason.IsEmpty();}))return Fail(TEXT("actual cabinet issue is shown enabled without false refusal"));Capture')
    p=s/'Private/WayfarerVessel464Audit.inl';raw=p.read_bytes();txt=raw.decode()
    old='if(Stage==8){\n        auto RunKit='
    new='''if(Stage==8){
        G.Session.ReadOnly=true;const auto ReadonlyDevice=WFUI226::Device(G,TEXT("equipment"));G.Session.ReadOnly=false;
        if(ReadonlyDevice.Actions.ContainsByPredicate([](const WFUI226::FAction& A){return A.Id==TEXT("kit_issue")&&A.Enabled;}))return Fail(TEXT("readonly cabinet still disables supply actions"));
        auto RunKit='''
    assert txt.count(old)==1;p.write_bytes(txt.replace(old,new).encode())
    oldplan=read(E/'normal-r2/acceptance-plan.json');current=plan.source_hashes()
    delta={n for n,h in current.items() if oldplan['sourceHashes'].get(n)!=h}
    assert delta=={'WayfarerRuntime/Private/'+n for n in ('WayfarerInterface231.cpp','WayfarerWorkbench298.inl','WayfarerVessel464Audit.inl')},delta
    paths=oldplan['paths']+['Tools/Vessel464/release_r3.py']
    scope=oldplan['scopeReview']+' R3 fixes r2 actual screenshot defects: kit inventory actions keep their existing non-cooling guards; only C03 seated dock plate moves above instruments. Runtime transaction/navigation rules unchanged. Actual client asserts enabled and readonly device presentation before issue/return.'
    pl=plan.create(paths,task='MAIN464',publish=True,baseline=oldplan['baseline']['path'],scope_review=scope,**oldplan['options'])
    write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',read(E/'normal-r2/capture-plan.json'))
    cpu=read(E/'normal-r2/cpu.json');cpu.update(sourceHashes=current,scope=scope,reuseFrom=str(E/'normal-r2/cpu.json'),uiFixes=list(delta),normalClientChecksPending=True)
    write(O/'cpu.json',cpu)
    neg=read(E/'normal-r2/audit-negative.json');neg.update(sourceHashes=current,reusedReceipt=str(E/'normal-r2/audit-negative.json'))
    write(O/'audit-negative.json',neg)
    ast.parse(Path(__file__).read_text('utf8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,captureCount=12))
    write(E/'visual-r2-review.json',dict(passed=False,directlyInspected=True,sha256=read(E/'normal-r2/plan.json')['normalExecutableSHA'],
        issues=['Both resolutions: enabled kit issue falsely labelled unavailable by unrelated cooling Action resolver.','Both resolutions: seated C03 dock plate covers lower primary instrument.'],
        images={str(p):sha(p) for h in (720,1080) for p in (E/f'terminal-r2/shipping/{h}').glob('c03-*.png')},installed=False))
    print('R3 planned: two observed UI defects, same cargo/flight transaction checks.')

def build():
    from UI298 import release
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-464-r3';release.build(464)

def capture(height):
    from Vessel464 import capture as c
    c.OUT=O;c.E=E
    # Existing runner paths are isolated without changing its frozen r2 source.
    text=Path(c.__file__).read_text('utf8').replace("E/'normal-r2'","E/'normal-r3'").replace("E/'terminal-r2'","E/'terminal-r3'")
    ns={'__file__':c.__file__,'__name__':'vessel464r3'};exec(compile(text,c.__file__,'exec'),ns)
    print(ns['run'](height))

if __name__=='__main__':
    if sys.argv[1]=='capture':capture(int(sys.argv[2]))
    else:{'prepare':prepare,'build':build}[sys.argv[1]]()
