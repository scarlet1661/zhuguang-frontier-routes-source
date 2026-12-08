"""Stage the rock group through the ordinary site loader in a private MAIN713 Shipping build."""
import argparse
from pathlib import Path
import sys

if __name__ == '__main__' and sys.argv[1:]==['compile']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release

from candidate_review import game, observe_stop_request
from notch713_release import archived
from Workflow import plan
from Workflow.resource_budget import reserve

base=game.lab/'Automation/Evidence/Notch713'
out=base/'rock-group/isolated'
layout=game.lab/'Content/World428/Data/environment571.json'
kinds={'C00':'RockMain','C01':'RockB','C02':'RockB','C08':'Boulder','C09':'Boulder','C10':'Boulder'}
private='/Game/Inspection713Cluster/Meshes/SM_'
keyroot='WayfarerRuntime/Private/'


def candidate_layout(ids, uv=False):
    if not ids or len(set(ids))!=len(ids) or not set(ids)<=kinds.keys():
        raise ValueError('Supply distinct IDs from the approved local cluster')
    delivery=game.read(base/'rock-group/contact-constraints.json')
    cluster=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/analysis-c00-cluster-p0'
    assert game.digest(cluster/'SHA256SUMS.txt')==delivery['clusterManifestSHA']
    assert game.digest(layout)==game.read(cluster/'data/cluster.json')['layout']['sha256']
    table=game.read(layout)
    selected={r['id']:r for r in table['instances'] if r['id'] in ids}
    assert set(selected)==set(ids)
    for name,row in selected.items():
        assert row['layer']=='middle' and row['asset'].endswith('SM_W04_Mine_'+kinds[name])
        row['visualAsset']=mesh_path(name,uv)
    return table


def mesh_path(key, uv):
    if uv=='all' or (uv and key in ('C00','C02')):
        return private.replace('Cluster/', 'ClusterUV/')+key
    return private+key


def staged_sources(target=out, uv=False):
    current=game.read(base/'normal/static.json')['sourceHashes']
    changes={}
    def load(name):
        key=keyroot+name
        path=game.lab/plan.SOURCE/key
        assert game.digest(path)==current[key]
        return path.read_text('utf-8')
    def save(name,body):
        path=target/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(body.encode('utf-8'))
        changes[keyroot+name]=path
    def replace(body,before,after):
        if body.count(before)!=1:
            raise ValueError('MAIN713 source anchor changed: '+before)
        return body.replace(before,after)
    name='WayfarerBeltEnvironment.cpp'
    body=load(name)
    anchor='        if(!Display.IsEmpty()&&(P.Id!=TEXT("C00")'
    accepted='||\n                '.join(
        f'(P.Id==TEXT("{key}")&&Asset==Prefix+TEXT("{value}"))' for key,value in kinds.items())
    body=replace(body,anchor,
        f'        const bool Cluster=P.Layer==TEXT("middle")&&Display==FString(TEXT("{private}"))+P.Id&&\n'
        f'            ({accepted});\n        if(!Display.IsEmpty()&&!Cluster&&(P.Id!=TEXT("C00")')
    body=replace(body,'P.Contact=LoadObject<UStaticMesh>(nullptr,*Contact);',
                 'P.Contact=Cluster ? P.Visual : LoadObject<UStaticMesh>(nullptr,*Contact);')
    if uv:
        prefix=f'FString(TEXT("{private}"))'
        uvprefix=mesh_path('C00',True)[:-3]
        expression=(f'FString(TEXT("{uvprefix}"))' if uv=='all' else
                    f'FString((P.Id==TEXT("C00")||P.Id==TEXT("C02"))?TEXT("{uvprefix}"):TEXT("{private}"))')
        body=replace(body,prefix,expression)
    save(name,body)
    # Include all component paths and pairing flags in the result. The caller
    # compares them to the staged table, catching a missing/overridden data pak.
    name='WayfarerCavern613Audit.inl'
    body=replace(load(name),'{"samples",Images},{"track",Track}',
                 '{"rockGroup",R.Stations->AuditMineEnvironment571()},{"samples",Images},{"track",Track}')
    save(name,body)
    name='WayfarerC00Manual713Audit.inl'
    body=load(name)
    first='Query->GetStaticMesh()->GetName()!=TEXT("SM_C00Notch_Query")||'
    last='Visual->GetStaticMesh()->GetName()!=TEXT("SM_W04_Mine_RockMain_C00Notch")||'
    body=replace(body,first+'\n       '+last,
        f'Query->GetStaticMesh()!=Visual->GetStaticMesh()||\n       Visual->GetStaticMesh()->GetPathName()!=TEXT("{mesh_path("C00",uv)}.SM_C00")||')
    body=replace(body,'TEXT("C00-manual-713")','TEXT("cluster-manual-713")')
    save(name,body)
    return changes


def compile_review(target=out, uv=False):
    from beacon_distance671 import build
    changes=staged_sources(target,uv)
    expected=game.read(base/'normal/static.json')['sourceHashes'].copy()
    expected.update({k:game.digest(path) for k,path in changes.items()})
    folder=target/'build'
    receipt=folder/'build.json'
    if receipt.exists():
        old=game.read(receipt)
        if old['sourceHashes']==expected and old['hostRestored'] and game.digest(folder/old['binary'])==old['sha256']:
            return
    sources=archived()|changes
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),out/'authorization.json',0)
    with reserve('build'):
        build(folder,713,isolated_sources=sources)
    result=game.read(receipt)
    assert result['sourceHashes']==expected and result['hostRestored']
    assert game.digest(folder/result['binary'])==result['sha256']


def verify_mount(table,metrics):
    audit=metrics['rockGroup']
    pieces={p['id']:p for p in audit['pieces']}
    assert audit['passed'] and len(table['instances'])==len(pieces)==audit['instances']==61
    for row in table['instances']:
        actual=pieces['belt_mine/environment/'+row['layer']+'/'+row['id']]
        visual=row.get('visualAsset',row['asset'])
        query=(visual if visual in (mesh_path(row['id'],False),mesh_path(row['id'],'all')) else '/Game/Inspection669Contact/SM_C00Notch_Query'
               if 'visualAsset' in row else '/Game/World428/Placed/'+row['asset'].rsplit('/',1)[1])
        assert actual['paired'] and actual['asset'].split('.')[0]==visual and actual['queryAsset'].split('.')[0]==query, row['id']
        assert all(abs(actual[k]-v)<.05 for k,v in zip(('x','y','z'),row['locationUeCm']))
        assert abs(actual['scale']-row['scale'])<.00001


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('compile','table','sources'))
    p.add_argument('ids',nargs='*')
    args=p.parse_args()
    if args.action=='compile':
        observe_stop_request()
        compile_review()
    elif args.action=='sources':
        staged_sources()
    else:
        table=candidate_layout(args.ids)
        out.mkdir(exist_ok=True,parents=True)
        game.write(out/'environment-candidate.json',table)
