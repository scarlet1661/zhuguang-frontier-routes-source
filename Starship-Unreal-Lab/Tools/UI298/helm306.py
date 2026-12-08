"""Verify the two approach measurements in the instrument, chase view and normal navigation."""
import ctypes
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
import release
OUT=release.E/'Helm306/r2'
release.OUT=OUT/'normal'
release.DEST=release.LAB/'Builds/Wayfarer-Preview-306-r2'

def native():
    from types import SimpleNamespace
    sys.path.insert(0,str(HERE.parent))
    from UI297 import verify as guards
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('helm306')
    def instrument(hud,sales):
        hud,sales=guards.instrument(hud,sales)
        anchor='Measurements=Widget->Measure296();'
        return hud,guards.trade.one(sales,anchor,anchor+r'''
        FWayfarerApproachHistory Sample;
        double Time=0.;
        auto Measure=[&](double Dt,double Radial){
            auto At=[&](double T){return FVector2D(8.+T*20.,320.-T*Radial);};
            Sample.Advance(Dt,At(Time),At(Time+Dt));Time+=Dt;
        };
        for(int J=0;J<29;++J)Measure(.02,0.);
        const bool NoEarlySample=!Sample.Ready();
        Measure(.02,0.);
        const bool Lateral=Sample.Ready()&&FMath::IsNearlyEqual(Sample.Change.X,12.,.001)&&Sample.Change.Y==0.;
        Sample.Reset();Time=0.;
        for(int J=0;J<25;++J)Measure(J%2?.053:.014,-17.);
        const bool Away=Sample.Ready()&&FMath::IsNearlyEqual(Sample.Change.Y,10.2,.001)&&FMath::IsNearlyEqual(Sample.Change.X,12.,.001);
        auto& G306=*R.Game;
        G306.ApproachHistory=Sample;G306.Pause();const bool PauseClears=!G306.ApproachHistory.Ready();G306.Resume();
        G306.ApproachHistory=Sample;const bool PanelClears=G306.OpenPanel(TEXT("map"))&&!G306.ApproachHistory.Ready();G306.ClosePanel();
        Set(Measurements,"approachHistory",Make({{"noEarlySample",NoEarlySample},{"lateral",Lateral},{"recedingVariableStep",Away},{"pause",PauseClears},{"terminal",PanelClears}}));
        if(!NoEarlySample||!Lateral||!Away||!PauseClears||!PanelClears)return {};
''')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    guards.trade.main(suite=SimpleNamespace(HERE=HERE,SOURCES=guards.SOURCES,WIDGET=guards.WIDGET,
        OUT=OUT/'stability',BUILD_WAIT=600,CAPTURE=False,CAPTURE_REASON='Complete-client renders are separate.',
        validate_native=guards.validate_native,instrument=instrument))

def review():
    from PIL import Image,ImageDraw,ImageFont
    result={}
    exe=release.read(release.OUT/'plan.json')['normalExecutableSHA']
    for case,phase in [('yaw',51),('overspeed',52),('stop',55)]:
        for size in (720,1080):
            name=f'{case}{size}'
            job=release.read(release.OUT/(name+'.json'))
            assert job['passed'] and job['sha256']==exe and not job['osInput'] and not job['nativeWindows'] and not job['personalSaveAccessed']
            folder=Path(job['output'])
            rows=release.read(folder/f'phase-{phase}.json')['presentationMetrics']['images']
            for seat,chase in zip(rows[::2],rows[1::2]):
                for key in ('event','hasTrend','speedChange','closingSpeed','distanceM','speedMps','trendCaption','rangeCaption'):
                    assert seat[key]==chase[key],(name,key)
                for row in (seat,chase):
                    file=folder/row['file']
                    with Image.open(file) as image:assert image.size==(size*16//9,size)
                    row['sha256']=release.sha(file)
            frames={row['event']:row for row in rows[::2]}
            assert frames['docked']['dock']=='relay' and not frames['docked']['hasTrend']
            if case=='overspeed':
                slow=frames['slowing'];edge=frames['brake_edge']
                assert slow['hasTrend'] and abs(slow['speedChange']-(slow['speedMps']-edge['speedMps']))<.01
                assert abs(slow['closingSpeed']-(edge['distanceM']-slow['distanceM'])/.6)<.03
                assert slow['trendCaption']=='▼ 12 m/s' and frames['brake_advised']['speedChange']>0
                assert frames['resumed']['speedChange']==slow['speedChange'] and frames['resumed']['auto']
            elif case=='stop':
                stopped=frames['stopped']
                assert stopped['speedMps']==0 and stopped['distanceM']>0 and not stopped['dock']
                assert stopped['trendCaption']=='静止' and stopped['rangeCaption']=='持距'
                assert frames['resumed']['auto'] and frames['aligning']['hasTrend']
            else:
                assert frames['off_axis']['hasTrend'] and abs(frames['off_axis']['rightDeg'])>18
            result[name]=dict(directory=folder.relative_to(release.LAB).as_posix(),frames=rows)
        for a,b in zip(result[case+'720']['frames'],result[case+'1080']['frames']):
            for key in ('event','view','trendCaption','rangeCaption'):assert a[key]==b[key]
    release.write(OUT/'approach-frames.json',dict(exeSHA256=exe,captures=result))
    sheet=Image.new('RGB',(1536,932),(14,22,26))
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    shots=[('yaw','off_axis','seat','手动偏航'),('overspeed','slowing','chase','X 制动后 0.6 秒'),
           ('stop','stopped','seat','港外停稳'),('stop','aligning','chase','C 接管后自动对位')]
    for i,(case,event,view,title) in enumerate(shots):
        capture=result[case+'1080']
        row,=[x for x in capture['frames'] if x['event']==event and x['view']==view]
        x=i%2*768;y=i//2*466
        draw.text((x+12,y+1),title+'  ·  '+row['rangeCaption'],font=font,fill=(230,239,236))
        with Image.open(release.LAB/capture['directory']/row['file']) as image:
            sheet.paste(image.convert('RGB').resize((768,432),Image.Resampling.LANCZOS),(x,y+34))
    sheet.save(OUT/'approach-review.jpg',quality=94)
    detail=Image.new('RGB',(1080,564),(14,22,26))
    canvas=ImageDraw.Draw(detail)
    for i,size in enumerate((1080,720)):
        cap=result[f'overspeed{size}']
        row,=[r for r in cap['frames'] if r['view']=='seat' and r['event']=='slowing']
        with Image.open(release.LAB/cap['directory']/row['file']) as image:
            area=tuple(round(v*size/1080) for v in (250,770,1600,1080))
            detail.paste(image.crop(area).convert('RGB').resize((1080,248),Image.Resampling.LANCZOS),(0,i*282+34))
        canvas.text((10,i*282+1),f'{size}p 驾驶仪实拍局部  ·  X 后 0.6 秒',font=font,fill=(230,239,236))
    detail.save(OUT/'braking-console.jpg',quality=95)
    print('Verified',sum(len(c['frames']) for c in result.values()),'client frames.')

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(306,desktop_candidate=False)
    elif mode=='review':review()
    elif mode=='native':native()
    elif mode in ('yaw720','yaw1080','overspeed720','overspeed1080','stop720','stop1080','flow'):release.smoke(mode)
    else:raise ValueError(mode)
