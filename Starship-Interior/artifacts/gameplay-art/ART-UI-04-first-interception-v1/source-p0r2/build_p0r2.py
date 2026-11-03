# ART-UI-04-FIRST-INTERCEPTION p0r2 (Claude): builds interception-sample.html from p0r2.json. The frames stay beside the page in
# frames/720 and frames/1080; what each moment shows, and what was taken out, goes to the side panel (never on the card).
# Usage: python build_p0r2.py <template> <work dir>
import sys, os, json
TPL, W = sys.argv[1:3]
P = json.load(open(os.path.join(W, 'p0r2.json'), encoding='utf-8'))
STATES = [
    ('e1-contact', '驾驶座', '脱离', 'escape', '<span class="inst">现装，未改</span>：停船，航行台「手动待命　0 m/s」；遭遇框「敌对目标　截击艇」只有「脱离」；目标框与距离。遭遇占用航行台时不显示「C 接管」。'),
    ('e2-escaping', '驾驶座', '—（脱离进行中）', None, '<span class="inst">现装</span>：「脱离中　33%」，手动 120 m/s。<span class="fix">建议</span>：截击艇已出画，去掉原位置残留的距离字样。'),
    ('e2b-reopened', '驾驶座', '—（脱离进行中）', None, '<span class="inst">现装</span>：读档后从同一刻继续。<span class="fix">建议</span>：去掉读档后弹出的「舷梯收拢中 · 推进锁定」「已载入 …」和「限速」；720p 那次遭遇框画到了上方，放回原位。读档后应与存档前一样。'),
    ('e4-clear', '追尾', '按 C 恢复原航线', 'travel', '<span class="inst">现装</span>：遭遇框「已脱离截击艇」「导航接管　C」，实机这一刻切到了追尾视角。<span class="fix">建议</span>：去掉读档通知「已载入 …」。'),
    ('e5-resumed', '驾驶座', '—（正常航行，留给窗外）', None, '<span class="inst">现装</span>：C → travel，通知「导航接管」。与 p0r1 的 e5 相同（720p 逐字节）。')]
data = {'states': [{'id': i, 'view': v, 'decide': d, 'hot': h, 'note': n} for i, v, d, h, n in STATES],
        'tiers': {t: {'frames': {i: T['frames'][i]['file'] for i, *_ in STATES}, 'hot': T['hot']} for t, T in P['tiers'].items()}}
for t, T in data['tiers'].items():
    assert all(os.path.isfile(os.path.join(W, *f.split('/'))) for f in T['frames'].values()), t
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
open(os.path.join(W, 'interception-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(data, ensure_ascii=False)))
print('BUILD_P0R2', len(STATES), 'states', list(data['tiers']))
