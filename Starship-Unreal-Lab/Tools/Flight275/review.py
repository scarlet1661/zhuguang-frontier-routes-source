"""Record the specific rendered frames reviewed, without claiming manual play."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
from shipping import OUT,read,write,sha

def main():
    rows=[]
    # Actual screenshots opened for review after the stable-view timing fix.
    chosen={1080:['flight275-35-05.png','flight275-35-09.png','flight275-36-04.png','flight275-36-10.png','flight275-36-13.png'],
            720:['flight275-35-09.png','flight275-36-04.png','flight275-36-11.png','flight275-36-15.png']}
    for size in (1080,720):
        s=read(OUT/f'shipping-{size}.json');assert s['passed'] and s['pid'] is None and s['phases']==[35,36]
        p=Path(s['output']);security=read(p/'security-after.json')
        assert security['readable'] and security['uacEventCount']==0 and not security['firewallEvents']
        phases=[]
        for n in (35,36):
            r=read(p/f'phase-{n}.json');m=r['presentationMetrics']
            assert r['passed'] and m['normalFrameDelta'] and not m['humanHandlingVerified']
            phases.append(dict(phase=n,checks=len(r['checks']),seconds=m['simulatedSeconds'],frames=m['frames'],
                images=len(m['images']),cameraSamples=len(m['samples']),
                startPenetratingSamples=sum(bool(x['startPenetrating']) for x in m['samples'])))
        rows.append(dict(resolution=size,evidence=str(p),phases=phases,security=security,
            visuallyReviewed=[dict(file=str(p/n),sha256=sha(p/n)) for n in chosen[size]]))
    r=dict(task='MAIN275',passedForContinuousFlightPreview=True,normalTime=True,humanHandlingVerified=False,
        reviewed=rows,scope='连续航路启动、原C/X/V委托、正常帧模拟、二进程续航和货运；合成观察者首次入座，无OS输入。',
        findings=['离港、量子、制动、偏离后返回、到站进近与结算连通；驾驶仪表正确显示量子和剩余时间。',
                  '第三人称随航行方向变化，量子窗边/舱外效果可见，HUD未被特效盖住。',
                  '上一轮切换瞬间截图已用稳定后0.5秒采样排除，未据此改仪表。'],
        limitations=['驾驶正前方仍偏空，星系天体分层和近中远参照未完成；不是完整运动感/世界观感验收。',
                     '当地低速进港仍保留观察船体的镜头，不宣称所有相机姿态与手动驾驶已验证。',
                     '无真人手感、自由航向或全部航路视觉验证。'],
        productionInstalled=False,testPackagePublished=False,personalSaveAccessed=False)
    write(OUT/'visual-review.json',r)
    print('Recorded dual-resolution normal-time flight; full-world visuals remain open')

if __name__=='__main__':main()
