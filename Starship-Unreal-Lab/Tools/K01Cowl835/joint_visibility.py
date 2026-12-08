"""Check what the two Ship cameras see through the re-formed shoulder intersections."""
import json
import sys
from pathlib import Path

from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path.insert(0, str(TOOLS / 'K01Cowl834'))
import roof_probe


def main():
    base = [TOOLS / n / 'model/manifest.json' for n in ('K01Cowl833', 'K01Cowl834')]
    candidate = HERE / 'model/manifest.json'
    old = roof_probe.assembly(base)
    new = roof_probe.assembly([*base, candidate])
    measure = roof_probe.measure
    measure.prior.VIEWS['grazing'] = ((-1430.,1260.,37.), 4.624604, -56.840434, 55., (0,0,1920,1080))
    close = measure.Camera('grazing')
    # These windows sit inside the assembled joint in the original 1080p
    # photograph, away from the free outline of the housing or the nozzle.
    windows = {'upper fold to wall': (850,205,1080,352),
               'sidewall to shoe': (900,674,1060,750),
               'shoe to side sill': (1010,762,1160,807)}
    report = {}
    for name, (x0,y0,x1,y1) in windows.items():
        counts = dict(rays=0, baselineOpen=0, candidateOpen=0, newlyOpen=0,
                      visibleSurfaceMovedOver2cm=0)
        for y in range(y0, y1, 2):
            for x in range(x0, x1, 2):
                d = Vector(close.ray(x+.5, y+.5)).normalized()
                a = old[0].ray_cast(Vector(close.eye), d)
                b = new[0].ray_cast(Vector(close.eye), d)
                counts['rays'] += 1
                counts['baselineOpen'] += a[2] is None
                counts['candidateOpen'] += b[2] is None
                counts['newlyOpen'] += a[2] is not None and b[2] is None
                if a[2] is not None and b[2] is not None:
                    counts['visibleSurfaceMovedOver2cm'] += int(abs(b[3]-a[3]) > 2)
        report[name] = counts

    # Preserve the circular opening, checking both emitters from the actual
    # stern camera instead of inferring clearance from the colour of a screenshot.
    views = [(tree,[label[:2] for label in labels]) for tree,labels in (old,new)]
    pixels = [measure.prior.read_view(view, measure.prior.VIEWS['stern']) for view in views]
    cores = {}
    for key in ('part_02513','part_02514'):
        a,b = [{xy for xy,hit in p.items() if hit[0]==key} for p in pixels]
        cores[key] = dict(baseline=len(a), candidate=len(b), lost=len(a-b))
    lip = {}
    for x,y in ((1085,253),(1092,271),(1100,251),(1074,546)):
        h = roof_probe.trace(new, close, x, y)[0]
        lip[f'{x},{y}'] = dict(part=h['part'], slot=str(h['slot']), point=h['point'])
    result = dict(hashes={k:v['sha256'] for k,v in json.loads(candidate.read_bytes())['parts'].items()},
                  stridePx=2, camera='joint-grazing 1080p', joints=report, sternCores=cores,
                  shoulderPaintProbes=lip)
    dest = TOOLS.parent / 'Automation/Evidence/K01Cowl835/review/joint-visibility.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result, indent=2))
    assert all(r['newlyOpen'] == 0 for r in report.values()), report
    assert all(r['baseline'] > 0 and r['lost'] == 0 for r in cores.values()), cores


if __name__ == '__main__':
    main()
