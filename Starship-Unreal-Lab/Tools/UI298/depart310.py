"""Verify departure from the cargo desk using the normal game and synthetic freight saves."""
import ctypes
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from return309 import release, stability

OUT = release.E / 'Departure310'
release.OUT = OUT / 'final/normal'
release.DEST = release.LAB / 'Builds/Wayfarer-Preview-310-final'


def review():
    program = release.read(release.OUT / 'plan.json')['normalExecutableSHA']
    shots = {}
    for height in (720, 1080):
        run = release.read(release.OUT / f'return{height}.json')
        assert run['passed'] and run['sha256'] == program and run['phases'] == [61, 62, 63]
        assert not any(run[k] for k in ('personalSaveAccessed', 'osInput', 'nativeWindows'))
        root = Path(run['output'])
        report = release.read(root / 'phase-62.json')
        rows = {r['event']: r for r in report['presentationMetrics']['images']}
        for event in ('last-return', 'ready', 'depart-failed', 'departed', 'work-in-flight'):
            r = rows[event]
            assert r['onBoard'] == 24 and r['ore'] == 4 and r['balance'] == 2388
        assert rows['last-return']['cargoBusy'] and not rows['ready']['cargoBusy']
        failure = rows['depart-failed']
        assert failure['saveFailed'] and not failure['cruise'] and failure['flightDock'] == 'relay'
        assert failure['texts'].count('启航未保存，仍在泊位。') == 1
        assert all('航行已暂停' not in t and '这一步未生效' not in t for t in failure['texts'])
        for event in ('departed', 'work-in-flight'):
            r = rows[event]
            assert r['cruise'] and not r['flightDock'] and not r['saveFailed']
            assert not r['pfdDocked'] and r['rampStowed'] and r['speedMps'] >= 5
        assert '航线与船务' in rows['departed']['texts'] and not any(t.startswith('冷却泵组') for t in rows['departed']['texts'])
        equipment = rows['work-in-flight']['texts']
        assert '设备' in equipment and any(t.startswith('冷却泵组') for t in equipment)
        assert rows['complete']['onBoard'] == 4 and rows['complete']['balance'] == 4018
        for r in rows.values():
            path = root / r['file']
            with Image.open(path) as img:
                assert img.size == (height * 16 // 9, height)
            r['sha256'] = release.sha(path)
        shots[str(height)] = dict(directory=str(root.relative_to(release.LAB)), frames=rows)
    release.write(OUT / 'review.json', dict(program=program, passed=True, views=shots))
    sheet = Image.new('RGB', (1440, 882), '#0d171a')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 21)
    ref = shots['1080']
    for idx, (key, title) in enumerate((
        ('last-return', '货已上船 · 等待搬运车归位'), ('depart-failed', '启航写入失败 · 留在原位重试'),
        ('departed', '启航成功 · 直接看到驾驶前窗'), ('work-in-flight', '途中按 F3 · 主动查看设备'))):
        x, y = idx % 2 * 720, idx // 2 * 441
        draw.text((x + 10, y + 2), title, font=font, fill='#e6efec')
        with Image.open(release.LAB / ref['directory'] / ref['frames'][key]['file']) as img:
            sheet.paste(img.resize((720, 405), Image.Resampling.LANCZOS), (x, y + 36))
    sheet.save(OUT / 'departure.jpg', quality=94)


if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode, = sys.argv[1:]
    if mode == 'build':
        release.build(310, desktop_candidate=False)
    elif mode in ('return720', 'return1080', 'flow'):
        release.smoke(mode)
    elif mode == 'review':
        review()
    elif mode == 'stability':
        stability()
    else:
        raise SystemExit('build | return720 | return1080 | flow | review | stability')
