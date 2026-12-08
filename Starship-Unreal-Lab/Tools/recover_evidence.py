"""Reconstruct operational indexes, not lost historical test results (MAIN-131).

Reads authored assets/snapshots only. No save folders or account configuration.
Writes only new evidence, refusing replacements. UE inventory is a separate
fixed read-only commandlet so it cannot silently regenerate edited assets.
"""
import datetime, hashlib, json, re
from pathlib import Path

LAB=Path(__file__).resolve().parents[1]
E=LAB/'Automation/Evidence'
UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def put(name,data):
    with (E/name).open('x',encoding='utf-8') as f: json.dump(data,f,ensure_ascii=False,indent=2)
def main():
    source=json.loads((LAB/'SourceData/ship.json').read_text(encoding='utf-8'))
    manifest=json.loads((LAB/'SourceData/import-manifest.json').read_text(encoding='utf-8'))
    prefab=LAB.parent/'Starship-Unity-Lab/Assets/Wayfarer/Generated/Kestrel.prefab'
    assert sha(prefab)==source['sourcePrefabHash'],'Unity source baseline changed; review before reconstruction'
    provenance={'reconstructed':True,'reconstructedAt':UTC,'historicalOriginalRecovered':False,
                'reason':'MAIN-131 UAT log-folder cleanup on 2026-10-23 01:26; current sources only'}
    put('coordinate-calibration.json',dict(provenance,blender_to_unreal=manifest['axes'],source='SourceData/import-manifest.json',sourceHash=sha(LAB/'SourceData/import-manifest.json')))
    # Establish a NEW protection baseline. Never label this a pre-incident one.
    from prepare_source import protected
    unity=protected()
    assets={p.relative_to(LAB).as_posix():sha(p) for p in sorted((LAB/'Content').rglob('*')) if p.is_file() and p.suffix in ('.uasset','.umap')}
    put('recovery-protection-baseline.json',dict(provenance,unity=unity,unreal=assets,
        limitations=['Cannot establish every pre-incident asset hash from this new snapshot.'],saveFilesAccessed=False))
    # Match source texture contents to original authored files and their .meta.
    # Multiple byte-identical textures must agree on sRGB before accepting them.
    extensions={p.suffix.lower() for p in (LAB/'SourceData/Textures').iterdir() if p.is_file()}
    texture_hashes={sha(p):p for p in (LAB/'SourceData/Textures').iterdir() if p.is_file()}
    matches={h:[] for h in texture_hashes}
    root=LAB.parent/'Starship-Unity-Lab'
    for p in (root/'Assets/Wayfarer').rglob('*'):
        if not p.is_file() or p.suffix.lower() not in extensions:continue
        h=sha(p)
        if h not in matches:continue
        meta=Path(str(p)+'.meta')
        if not meta.exists():continue
        flag=re.search(r'^\s*sRGBTexture:\s*([01])\s*$',meta.read_text(encoding='utf-8-sig'),re.M)
        if flag:matches[h].append({'path':p.relative_to(root).as_posix(),'srgb':flag[1]=='1','metaHash':sha(meta)})
    textures=[]
    for h,p in texture_hashes.items():
        found=matches[h];assert found and len({r['srgb'] for r in found})==1,(p.name,found)
        textures.append({'asset':'/Game/Wayfarer/Textures/'+p.stem,'srgb':found[0]['srgb'],'sha256':h,'unitySources':found})
    put('surface-source-contract.json',dict(provenance,textureSources=textures))
    # Exact cross products on preserved Unity triangle data, independent of UE
    # imported triangle totals. Static-label counts remain separately compared
    # against their preserved FBX-conversion manifest by verify_ship.
    meshes={}; audits={}
    def audit(mid):
        if mid in meshes:return meshes[mid]
        path=LAB/'SourceData/Meshes'/f'{mid}.json'
        m=json.loads(path.read_text());v=[tuple(q[k] for k in ('x','y','z')) for q in m['vertices']]
        zero=0;count=0
        for sub in m['submeshes']:
            t=sub['triangles']
            for i in range(0,len(t),3):
                a,b,c=(v[t[i+j]] for j in range(3));ab=[b[j]-a[j] for j in range(3)];ac=[c[j]-a[j] for j in range(3)]
                cross=[ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0]]
                zero+=all(x==0 for x in cross);count+=1
        meshes[mid]={'exactZero':zero,'triangles':count,'source':str(path.relative_to(LAB)),'sourceHash':sha(path)}
        return meshes[mid]
    for p in source['parts']:
        if p['visible'] and p.get('mesh'):audits[p['id']]=audit(p['mesh'])
    for c in source['colliders']:
        if c['type']=='MeshCollider':audits[c['id']]=audit(c['mesh'])
        else:assert all(c['size'][k]>0 for k in ('x','y','z'));audits[c['id']]={'exactZero':0,'triangles':12,'sourceType':'nondegenerate box'}
    audits['_provenance']=dict(provenance,labelCoverage='Original conversion manifest totals checked separately; no regenerated font geometry')
    put('degenerate-audit.json',audits)
    report=dict(provenance,incidentTimeLocal='2026-10-23T01:26:20',cause='UAT BuildPlugin received persistent Evidence as uebp_LogFolder; ClearLogFolder deleted its contents',
        scope='Automation/Evidence contents present before incident; original file inventory unavailable',
        knownMissing=['checkpoint.json','import-complete.json','assets-ready.json','coordinate-calibration.json','degenerate-audit.json','surface-source-contract.json','unity-protection-before.json','previous native logs/reports/Epic trace tools'],
        surviving=['Automation/Backups','Automation/Outbox','Automation/Prerequisites','Automation/CodeReleases','SourceData','Content','shared development log'],
        sourcePrefabMatches=True,sourceZeroAreaFaces=sum(x['exactZero'] for k,x in audits.items() if not k.startswith('_')),
        comparisonMapHash=sha(LAB/'Content/Wayfarer/Maps/KestrelLab.umap'),
        projectHash=sha(LAB/'逐光：边境航线.uproject'),unityFiles=len(unity),unrealAssets=len(assets),
        protections=['UAT removed from runtime build entry; unique ASCII temp host with native UBT','clear inherited UAT log-folder environment','first-install guard based on actual assets, not lost receipts'],
        historicalOriginalEvidenceRecovered=False,saveFilesAccessed=False)
    put('evidence-recovery.json',report)
    put('checkpoint.json',{'task':'MAIN-131','status':'full-gameplay-migration-in-progress','stage':'P1',
        'provenance':provenance,'incident':'evidence-recovery.json','moduleEnabledInProject':False,
        'implemented':['native mechanisms','character/controller','isolated playable map'],
        'verified':['native compilation','101 Unity/native mechanism poses'],
        'failed':['three stair-ascent lanes'],
        'remaining':['recover asset inventory and fresh comparison verification','stair ascent','station world','P2-P4 gameplay and isolated persistence','GPU and actual Play acceptance'],
        'historicalUserConfirmations':['MAIN-130 Epic card opens and startup association warning gone; see shared log'],
        'unityAndSaves':'Unity read-only; personal saves not accessed','desktopRelease':'Unity unchanged'})
    print(json.dumps({k:report[k] for k in ['sourcePrefabMatches','sourceZeroAreaFaces','unityFiles','unrealAssets','historicalOriginalEvidenceRecovered']}))
if __name__=='__main__':main()
