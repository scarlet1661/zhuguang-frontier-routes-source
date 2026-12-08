import json, sys
J = json.load(open(sys.argv[1] + r'\w\turn\turn15.json', encoding='utf-8')); print('segment', J['segment']['lengthM'], 'm')
for k, r in J['yaw'].items():
    runs = []; cur = None
    for s in r['samples']:
        st = 'out of frame' if not s['inFrame'] else ('visible' if s['visible'] else 'hidden by ' + s['blockedBy'])
        if cur and cur[0] == st: cur[2] = s['alongM']
        else: cur = [st, s['alongM'], s['alongM']]; runs.append(cur)
    lastVis = next((s for s in reversed(r['samples']) if s['visible']), None)
    print('yaw', k, 'visible', r['visibleSamples'], '/', r['inFrameSamples'], 'in frame; nearest visible to the crusher:', lastVis and (lastVis['alongM'], lastVis['pixel']))
    for st, a, b in runs: print('    %6.1f - %6.1f m  %s' % (a, b, st))
