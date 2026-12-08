"""Close MAIN274 technical receipts; keep visual and installation limits explicit."""
from pathlib import Path
import hashlib,json
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/MiningMaterials274-20261031'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf-8')

def main():
    rows=[]
    for size in (1080,720):
        run=read(OUT/f'flight{size}.json');directory=Path(run['output'])
        assert run['passed'] and run['pid'] is None and run['phases']==[28,29]
        for phase in (28,29):
            report=read(directory/f'phase-{phase}.json');metrics=report['presentationMetrics']
            assert report['passed'] and metrics['passed'] and all(x['passed'] for x in metrics['checks'])
            assert report['actualPackagedClient'] and not report['nativeWindow'] and not report['osInput']
            rows.append(dict(resolution=size,phase=phase,checks=len(metrics['checks']),images=len(metrics['images']),evidence=str(directory),reportSha256=sha(directory/f'phase-{phase}.json')))
    package=read(LAB/'Automation/Evidence/Playable273-20261031/static.json');root=Path(package['root'])
    assert all(sha(root/r)==h for r,h in package['hashes'].items())
    for name,folder in [('package-before.json','staging-p1-material-sample'),('p0-before.json','staging-p0')]:
        art=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1'/folder
        assert all(sha(art/r)==h for r,h in read(OUT/name).items())
    result=dict(task='MAIN274',status='original-preview-flight-observed-not-a-new-release',runs=rows,
        executable=package['exe'],sha256=sha(Path(package['exe'])),executableUnchanged=True,
        observations=['量子充能/巡航/退出效果在原样273可见，不是资源整体漏装。',
          '驾驶舱前方主要仍是黑底，效果偏窗边；方向、层次与速度的参照不足。',
          '青禾落坪的大气天空可见；不代表轨道到地表全段已经完善。',
          '连续航路与追尾相机默认未启，WorldLayers未进入正常渲染，候选尚未组成正式体验。'],
        reviewedImages={'1080':['flight-28-00-on.png','flight-28-02-on.png','flight-28-03-on.png','flight-29-04-on.png','flight-29-06-on.png','flight-29-07-on.png','flight-29-09-on.png'],'720':['flight-28-02-on.png']},
        limits=['固定真实Shipping夹具、加速模拟、配对视口图，角色Tick关闭；不是自然连续航程或人工驾驶手感。',
                '该结果不是矿港新材质GPU验收；新材质19度太阳与完整场景仍待验。'],
        allTestProcessesEnded=True,personalSaveAccessed=False,desktopUpdated=False,
        cleanup=read(OUT/'cleanup.json'),nextTask='MAIN275：正常启动配置组合连续航路和追尾相机，先CPU后同源Shipping')
    write(OUT/'flight-review.json',result)
    review=read(OUT/'review.json');review['cleanup']=result['cleanup'];review['flightFeedbackReceipt']=str(OUT/'flight-review.json');write(OUT/'review.json',review)
    print(json.dumps(dict(runs=len(rows),pairedImages=sum(x['images'] for x in rows),packageUnchanged=True,authorPackagesUnchanged=True)))
if __name__=='__main__':main()
