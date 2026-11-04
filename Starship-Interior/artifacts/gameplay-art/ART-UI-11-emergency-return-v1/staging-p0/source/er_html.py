# ART-UI-11 · 带伤紧急返港 (Claude): writes the clickable sample emergency-sample.html from er.template.html and work/data/frames.json.
# The player frames are loaded from player/ beside the page; the installed 已脱离截击艇 frame is ART-UI-04 p0r2 e4-clear, loaded by its
# path in the frozen package (not copied, not redrawn). Its hot area is the one p0r2 recorded for the installed button.
# Usage: python er_html.py <游戏 root> <work dir> <template>
import sys, os, json
ROOT, W, TPL = sys.argv[1:4]
F = json.load(open(os.path.join(W, 'data', 'frames.json'), encoding='utf-8'))
P0R2 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-04-first-interception-v1', 'staging-p0r2')
pr2 = json.load(open(os.path.join(P0R2, 'p0r2.json'), encoding='utf-8'))
REF = {r: '../../ART-UI-04-first-interception-v1/staging-p0r2/frames/%s/e4-clear.png' % r for r in ('720', '1080')}
for r in REF: assert os.path.exists(os.path.join(P0R2, 'frames', r, 'e4-clear.png'))
hot_ref = {r: {'travel': pr2['tiers'][r]['hot']} for r in ('720', '1080')}
DEST = F['data']['destination']
I, N = '<span class="inst">现装</span>', '<span class="new">新</span>'
STATES = {
    'k1-await': {'ref': REF, 'hot': ['travel'], 'nav': DEST, 'title': '1 · 已脱离截击艇', 'view': '追尾', 'decide': '按 C 让导航接管',
                 'note': I + '：遭遇框「已脱离截击艇」「导航接管　C」，原样引用 ART-UI-04 p0r2 e4。' + N + '：推进受损时，C 先打开去向框，不直接沿原航线续航。'},
    'k2-contract': {'frame': 'k2-contract', 'hot': ['near', 'yard', 'contract', 'confirm'], 'nav': DEST, 'title': '2 · 选去向（默认交付地）', 'view': '驾驶座',
                    'decide': '去最近安全港，去有船坞的港，还是沿原航线去交付地',
                    'note': N + '：去向框占用航行台，位置同遭遇框，底边对齐，只有一个主动作。三行由近到远：最近安全港远望站（无船坞）、有船坞的启明港、交付地石脊矿港（无船坞）。船坞写在每行同一列。默认选中交付地，所以连按两次 C 仍是现装的「沿原航线继续」，不会误改航。直线距离还没有数据来源，先留空。航行台仍显示正在执行的航线；右推进 67%，上限 170 m/s。'},
    'k2-near': {'frame': 'k2-near', 'hot': ['near', 'yard', 'contract', 'confirm'], 'nav': DEST, 'title': '2 · 选去向：最近安全港', 'view': '驾驶座', 'decide': '同上',
                'note': '主动作随选中行变为「导航前往远望站」。远望站没有船坞：到港只能补给和停靠，不能彻修。'},
    'k2-yard': {'frame': 'k2-yard', 'hot': ['near', 'yard', 'contract', 'confirm'], 'nav': DEST, 'title': '2 · 选去向：有船坞的港', 'view': '驾驶座', 'decide': '同上',
                'note': '主动作随选中行变为「导航前往启明港」。'},
    'k3-near': {'frame': 'k3-near', 'hot': ['brake'], 'nav': '远望站', 'next': 'k6-docked', 'nextLine': '（模拟时间）抵达远望站，停靠', 'title': '3 · 导航前往远望站', 'view': '驾驶座',
                'decide': '—（导航中；X 可交回手动）',
                'note': '航行台大字是导航目的地「远望站」，「导航接管」旁另写「交付地 石脊矿港」。' + N + '：交付地一行。航时和直线距离还没有数据来源，先留空；其余为实拍读数（28-01，量子巡航）。'},
    'k3-yard': {'frame': 'k3-yard', 'hot': [], 'nav': '启明港', 'title': '3 · 导航前往启明港', 'view': '驾驶座', 'decide': '—（导航中）',
                'note': '同上，导航目的地为启明港。到港后的彻修报价见 ART-UI-10 staging-yardquote，本样板不再走这条线。'},
    'k4-manual': {'frame': 'k4-manual', 'hot': ['takeover'], 'nav': '远望站', 'title': '4 · 途中交回手动', 'view': '驾驶座', 'decide': '按 C 让导航重新接管',
                  'note': I + '：手动、航行台「C 接管」、右上「导航接管　C」。导航目的地仍是远望站，交付地一行仍在。手动速度 120 m/s 为实拍读数（e2b）。'},
    'k5-resumed': {'frame': 'k3-near', 'hot': ['brake'], 'nav': '远望站', 'next': 'k6-docked', 'nextLine': '（模拟时间）抵达远望站，停靠', 'title': '5 · 导航重新接管', 'view': '驾驶座',
                   'decide': '—（导航中）', 'note': '与第 3 刻同一画面：重新接管后仍去远望站，不再问去向，也不回到交付地。'},
    'k6-docked': {'frame': 'k6-docked', 'hot': ['depart'], 'nav': DEST, 'title': '6 · 停靠远望站', 'view': '驾驶座', 'decide': '启航，继续前往交付地',
                  'note': I + '：底部停靠条「停靠 / 目的地 / 货舱」与「启航　C」。目的地是交付地石脊矿港，货舱 8 / 24 U 仍在船上。' + N + '：通知改为「已停靠 · 委托未交付」（现装在任何港都写「可卸货结算」）。远望站没有船坞，F2 不出「船坞 7」。'},
    'k7-contract': {'frame': 'k7-contract', 'hot': [], 'nav': DEST, 'title': '7 · 继续前往石脊矿港', 'view': '驾驶座', 'decide': '—（导航中）',
                    'note': '导航目的地就是交付地，航行台只写一个目的地，不出交付地一行。航时和直线距离留空。'}}
for k, s in STATES.items():
    if 'frame' in s:
        for r in ('720', '1080'):
            assert s['frame'] in F['hot'][r], (k, r)
            for h in s['hot']: assert h in F['hot'][r][s['frame']], (k, r, h)
data = {'states': STATES, 'hot': F['hot'], 'refHot': hot_ref, 'contract': {'name': F['data']['contract'], 'destination': DEST, 'units': F['data']['units']}}
html = open(TPL, encoding='utf-8').read(); assert html.count('/*@DATA@*/{}') == 1
open(os.path.join(W, 'emergency-sample.html'), 'w', encoding='utf-8', newline='\n').write(html.replace('/*@DATA@*/{}', json.dumps(data, ensure_ascii=False)))
json.dump(data, open(os.path.join(W, 'data', 'sample-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ER_HTML', os.path.getsize(os.path.join(W, 'emergency-sample.html')))
