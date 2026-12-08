"""Photograph what the windshield faces using the existing isolated Haven wall-toggle observer."""
import sys
from pathlib import Path
from pane_wall642 import L, flight_audit, probe, read, ref, seed, write
from canopy_probe656 import out

normal = out.parent / 'Tank650/normal/static.json'
template = Path(__file__).with_name('pane_wall642.inl')
marker = 'canopy656 local reflected source'


def identity():
    return dict(ordinary=ref(normal), geometry=ref(out/'probe.json'), template=ref(template),
                runner=ref(Path(__file__)), seed=ref(seed), task='MAIN656', testOnly=True)


def observer(name, raw):
    camera = read(out/'probe.json')
    code = template.read_text('utf-8')
    def coords(key):
        return ','.join(f'{x:.9f}' for x in camera[key])
    edits = {
        'canopy642 reflected wall isolation': marker,
        '1338.408126,2170.132335,879.064': coords('locationCm'),
        '-16.435337,-123.825222,0': coords('rotationDeg'),
        'SetFieldOfView(76)': f"SetFieldOfView({camera['hfov']})",
        'RequestScreenshot(ShotPath,true,false)': 'RequestScreenshot(ShotPath,false,false)',
    }
    for before, after in edits.items():
        assert code.count(before) == 1
        code = code.replace(before, after)
    return code.encode()


def validate(data):
    assert data['passed'] and not any(data[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
    metrics = data['presentationMetrics']
    rows = metrics['samples']
    assert metrics['restored'] and metrics['normalEntry'] and [r['visible'] for r in rows] == [True, False, True]
    assert rows[0]['fov'] == read(out/'probe.json')['hfov']
    assert all(all(r[k] == rows[0][k] for k in ('eye','rotation','fov','exposure','wall')) for r in rows)
    assert rows[0]['exposure'] == read(out/'probe.json')['views'][0]['camera']['exposure']


if __name__ == '__main__':
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    if sys.argv[1] == 'build':
        flight_audit.OUT = out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        write(out/'inputs.json', identity())
        flight_audit.build(prepare=identity, audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
                           edit_names={'WayfarerConsole603Audit.inl'}, edit_source=observer, marker=marker)
    elif sys.argv[1] == 'capture':
        probe.capture(out, normal, identity, validate, 'MAIN656', seed=seed, height=720)
    else:
        raise ValueError('build | capture')
