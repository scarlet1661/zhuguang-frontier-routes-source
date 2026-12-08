"""Read-only acceptance of the delivered UI15 P1 increment; reuse its bounded browser evidence."""
import json,hashlib,os,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-15-destination-overview-v1/staging-p1'
E=LAB/'Automation/Evidence/Manufacturing445'
rows=[]
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    digest,name=line.split(None,1);path=(P/name.lstrip('*')).resolve()
    assert path.is_relative_to(P.resolve()) and path.is_file() and not path.is_symlink()
    assert sha(path)==digest,(name,digest)
    rows.append(path.relative_to(P).as_posix())
assert set(rows)|{'SHA256SUMS.txt'}=={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}
node=Path(os.environ['USERPROFILE'])/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
code=r'''
const fs=require('fs'),path=require('path'),assert=require('assert'),p=process.argv[1];
const {adapt,list,FONT,SEC}=require(path.join(p,'overview-adapter.js')),data=JSON.parse(fs.readFileSync(path.join(p,'overview.json')));
const checks=[];function test(name,fn){fn();checks.push({name,passed:true});}
test('readable typography',()=>{assert(FONT===21&&SEC===18);});
test('valid active route overrides stale dock and display labels',()=>{const x=adapt({data,snapshot:{HasTransit:true,Valid:true,Origin:'haven',Destination:'relay'},flight:{dock:'meadow',destination:'mine_surface'}});assert(x.from==='haven'&&x.to==='relay'&&x.readOnly&&!x.docked);});
test('invalid source never resolves a localized name',()=>{const x=adapt({data,snapshot:{HasTransit:true,Valid:true,Origin:'启明港',Destination:'relay'},flight:{dock:'haven'}});assert(x.from===null&&x.to==='relay');});
test('no route or dock has no inferred origin or distance',()=>{const x=adapt({data,flight:{destination:'meadow'},preview:{valid:true,straightMetres:123}});assert(x.from===null&&x.to==='meadow'&&x.readout===null);});
test('docked selection has readable display primitives and finite distance',()=>{const x=adapt({data,flight:{dock:'haven',destination:'meadow'},preview:{valid:true,straightMetres:12345}});const t=list(x).filter(p=>p.t==='text');assert(x.docked&&!x.readOnly&&x.readout);assert(t.length&&t.every(p=>p.size>=18));});
test('pause and load flags do not rebuild endpoints',()=>{const x={data,snapshot:{HasTransit:true,Valid:true,Origin:'haven',Destination:'relay'}};assert.deepStrictEqual(adapt(x),adapt({...x,snapshot:{...x.snapshot,Suspended:true,JustLoaded:true}}));});
console.log(JSON.stringify({passed:true,checks}));
'''
r=subprocess.run([str(node),'-e',code,str(P)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
assert r.returncode==0,r.stderr.decode('utf8',errors='replace')
probes=json.loads(r.stdout);write(E/'ui15-probes.json',probes)
browser=read(P/'overview-check.json');assert browser['passed']==browser['total']==39 and not browser['errors']
images=[dict(path=str(p),sha256=sha(p)) for p in sorted((P/'frames').rglob('*.png'))];assert len(images)==6
receipt=dict(task='MAIN445',package=str(P),manifestSHA256=sha(P/'SHA256SUMS.txt'),fileCount=len(rows)+1,
    integrityPassed=True,cpuReviewPassed=True,closed=['E443-01','E443-02'],blockers=[],
    directlyViewedImages=images,observations=['720p names and legends are readable at normal size.','Fixed departure button remains separate from scrolling content.','Long-chain and in-transit layouts have no visible label overlap; no extra route or ship position invented.'],
    independentAdapterProbes=dict(path=str(E/'ui15-probes.json'),sha256=sha(E/'ui15-probes.json')),
    reusedAuthorBrowserEvidence=dict(path=str(P/'overview-check.json'),sha256=sha(P/'overview-check.json'),checks=39,rerun=False),
    limits=['CPU author design, not Shipping frames.','Actual Slate font, scroll/focus and cockpit protection require integration verification.','Layout needs engine work; currently not installed.'],
    decisions=['Use readable 21/18SU text and scroll region with independent fixed main action.','124SU default overflow is accepted; no need to redraw or shrink labels.','Ignore the optional duplicate mark conversion; reuse existing geometry.'],
    installed=False,unrealVerified=False,gpuVerified=False,authorReworkRequired=False)
write(LAB/'Docs/ArtContracts/ART-UI-15-destination-overview-main445-review.json',receipt)
print(json.dumps(dict(packageHash=receipt['manifestSHA256'],files=len(rows)+1,probes=len(probes['checks']),authorReworkRequired=False)))
