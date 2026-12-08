"""Return freight through the public workbenches, with two fresh client restarts."""
import ctypes
import sys
from pathlib import Path
import release

OUT=release.E/'Return309'
release.OUT=OUT/'normal'
release.DEST=release.LAB/'Builds/Wayfarer-Preview-309'
if '--final' in sys.argv:
    sys.argv.remove('--final')
    release.OUT=OUT/'final/normal'
    release.DEST=release.LAB/'Builds/Wayfarer-Preview-309-r2'

def stability():
    from types import SimpleNamespace
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from UI297 import verify as guards
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('return309')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    guards.trade.main(suite=SimpleNamespace(HERE=Path(__file__).parent,SOURCES=guards.SOURCES,
        WIDGET=guards.WIDGET,OUT=release.OUT.parent/'stability',BUILD_WAIT=600,CAPTURE=False,
        CAPTURE_REASON='Normal Shipping screenshots cover both resolutions separately.',
        validate_native=guards.validate_native,instrument=guards.instrument))

def review():
    from PIL import Image,ImageDraw,ImageFont
    runs={}
    for size in (720,1080):
        job=release.read(release.OUT/f'return{size}.json');folder=Path(job['output'])
        assert job['passed'] and job['phases']==[61,62,63] and not job['personalSaveAccessed'] and not job['nativeWindows'] and not job['osInput']
        assert job['sha256']==release.read(release.OUT/'plan.json')['normalExecutableSHA']
        rows={}
        for phase in (61,62):
            for row in release.read(folder/f'phase-{phase}.json')['presentationMetrics']['images']:
                file=folder/row['file']
                with Image.open(file) as im:assert im.size==(size*16//9,size)
                assert row['event'] not in rows
                row['sha256']=release.sha(file);rows[row['event']]=row
        assert len(rows)==14
        for k in ('refresh-failed','load-failed'):
            assert rows[k]['balance']==2388 and not rows[k]['cargoBusy']
        if release.OUT.parent!=OUT:
            for key,message in (('refresh-failed','订单刷新未保存，仍保留上一单。'),('load-failed','装货未保存，货物尚未转运。')):
                lines=rows[key]['texts']
                assert sum(message in line for line in lines)==1
                assert all('航行已暂停' not in line and '这一步未生效' not in line for line in lines)
        assert rows['ready']['onBoard']==24 and rows['complete']['onBoard']==4 and rows['complete']['balance']==4018
        runs[str(size)]=dict(folder=folder.relative_to(release.LAB).as_posix(),frames=rows)
    for k,a in runs['720']['frames'].items():
        b=runs['1080']['frames'][k]
        for name in ('balance','contract','stage','dock','cargoBusy','onBoard','received','paidPrevious','paidReturn'):
            assert a[name]==b[name],(k,name)
    release.write(release.OUT.parent/'return-frames.json',runs)
    sheet=Image.new('RGB',(1536,932),(14,22,26));draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for i,(k,title) in enumerate([('orders','卸完上一单 · 进入远望委托页'),('accepted','返程已接单 · 可以一键装货'),
                                  ('loading','保存成功 · 作业台跟踪装货'),('paid','返回启明 · 第二趟结算并卸货')]):
        x=i%2*768;y=i//2*466;draw.text((x+12,y+2),title,font=font,fill='#e6efeb')
        with Image.open(release.LAB/runs['1080']['folder']/runs['1080']['frames'][k]['file']) as im:
            sheet.paste(im.convert('RGB').resize((768,432),Image.Resampling.LANCZOS),(x,y+34))
    sheet.save(release.OUT.parent/'return-review.jpg',quality=94)

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(309,desktop_candidate=False)
    elif mode in ('return720','return1080','flow'):release.smoke(mode)
    elif mode=='stability':stability()
    elif mode=='review':review()
    else:raise ValueError(mode)
