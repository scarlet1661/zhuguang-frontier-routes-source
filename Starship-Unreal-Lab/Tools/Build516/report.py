"""Summarize measured builds; keep compilation and end-to-end time distinct."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Build516'


def read(p):return json.loads(p.read_text('utf-8-sig'))


def chart(path, title, subtitle, rows, maximum, unit, footnote):
    canvas=Image.new('RGB',(1280,620),'#101c29');d=ImageDraw.Draw(canvas)
    font=lambda size:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
    d.text((48,32),title,font=font(34),fill='#edf3f8')
    d.text((48,90),subtitle,font=font(20),fill='#aabac9')
    for i,(name,value,color) in enumerate(rows):
        y=154+i*74
        d.text((48,y),name,font=font(23),fill='#edf3f8')
        x=460;width=round(625*value/maximum)
        d.rounded_rectangle((x,y,x+625,y+35),radius=6,fill='#203244')
        if width:d.rounded_rectangle((x,y,x+max(width,3),y+35),radius=2,fill=color)
        d.text((1103,y),f'{value:g}{unit}',font=font(21),fill='#edf3f8')
    d.text((48,542),footnote,font=font(18),fill='#aabac9')
    d.text((48,578),'MAIN516 · 真实构建日志统计 / 非游戏画面',font=font(17),fill='#7794ac')
    canvas.save(path)


def main():
    runs={n:read(E/n/'result.json') for n in ('prime','noop','assets','local','restore')}
    assert all(r['passed'] and r['sourceUnchanged'] and r['testOnly'] and not r['desktopInstalled'] for r in runs.values())
    for n in ('noop','assets'):
        assert runs[n]['compileCount']==0 and runs[n]['executableSHA']==runs['prime']['executableSHA']
    for n in ('local','restore'):
        r=runs[n]
        assert r['compileCount']==2
        assert all('WayfarerBenchMotion.cpp' in s for s in r['compileLines'])
    assert runs['restore']['executableSHA']==runs['prime']['executableSHA']
    package=read(E/'asset-package-check.json')
    assert package['passed'] and package['changedUfsPresent']
    baseline=read(E/'baseline-and-scope.json')['baseline']
    cache=read(E/'cache-check.json');gate=read(E/'release-gate-check.json')
    assert cache['passed'] and gate['passed']
    measurements={n:{k:r[k] for k in ('compileCount','ubtSeconds','wallSeconds','executableSHA','cache')} for n,r in runs.items()}
    value=dict(task='MAIN516',passed=True,baseline=baseline,measurements=measurements,
        assetPackageProof=str(E/'asset-package-check.json'),ordinaryReleaseGatePreserved=True,
        sourceUnchanged=True,personalSaveAccessed=False,desktopInstalled=False,gpuUsed=False,
        limitations=['UBT time excludes staging, hashes, backups, cook and packaging.',
                    'Initial warmup is a real full compilation; another host build invalidates reuse.',
                    'Cook and packaging retain the existing full resource-dependency path.'])
    (E/'build-results.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf-8')
    chart(E/'compile-times.png','小更新不再重复全量编译','对比 UBT 编译与依赖检查时间；不代表整个封包耗时',[
        ('MAIN515 原构建',baseline['ubtSeconds'],'#dd946e'),
        ('本轮首次预热',sum(runs['prime']['ubtSeconds']),'#8394ac'),
        ('无改动',sum(runs['noop']['ubtSeconds']),'#61cfb6'),
        ('仅资源变化',sum(runs['assets']['ubtSeconds']),'#61cfb6'),
        ('单个源码文件变化',sum(runs['local']['ubtSeconds']),'#e5bb6e')],300,'s',
        '真实封包仍检查资源依赖；没有跳过 UBT，也没有用旧程序冒充新构建。')
    chart(E/'compile-counts.png','源码变化只重新编译受影响文件','统计 Compile 动作；单文件分别为 Editor 和 Shipping 编译一次',[
        ('本轮首次预热',runs['prime']['compileCount'],'#8394ac'),
        ('无改动',runs['noop']['compileCount'],'#61cfb6'),
        ('仅资源变化',runs['assets']['compileCount'],'#61cfb6'),
        ('单个源码文件变化',runs['local']['compileCount'],'#e5bb6e'),
        ('恢复测试改动',runs['restore']['compileCount'],'#8394ac')],350,'',
        '资源测试已解包核对新数据；测试改动已撤回，桌面继续使用已验 MAIN515。')
    print(json.dumps(dict(passed=True,measurements=measurements),ensure_ascii=False))


if __name__=='__main__':main()
