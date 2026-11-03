# ART-UI-10 (Claude): 带伤回港 - one cargo run 远望站 → 启明港 (BR-004) told on the three installed workbenches (F1 航行 / F2 靠港 /
# F3 作业, WayfarerWorkbench298.inl): buy a 抢修包 at port, take it from the ship's spare cabinet when the port drive is hit, limp in, get
# the 船坞 quote, 自备件彻修, take cargo again. Two saves at the same port on the same contract:
#   A 带件  cabinet 抢修包 1/2 (the ship's own kit, 舰载武器与防护 line 60), buys one more → 2/2; 购买后余额 80 CR, the engineer's wage
#          is reserved at departure (WayfarerEngineer.cpp, −80) → 0 CR in flight; the kit is still usable; at 启明港 the second kit is
#          the 自备件 of the 彻修.
#   B 带钱  cabinet 抢修包 0/2, 2,233 CR (the refit-voyage save, ART-UI-07-refit-voyage-v1), does not buy; in flight money buys nothing,
#          so the captain trims and runs for port; the 船坞 quote uses 港供件.
# Prices that are not decided (抢修包, 港供件, 工时, everything derived from them) stay blank; MAIN322/323 forbid inventing them.
# Writes work/dr.json (the states, read by the template and the checks) and the single-file sample.
# Usage: python dr_build.py <游戏 root> <package dir>
import sys, os, json, base64, io, hashlib
from PIL import Image
ROOT, K = sys.argv[1:3]; SRC = os.path.join(K, 'source-e325'); W = os.path.join(K, 'work-e325')     # E325-02 increment; staging-p0 stays frozen
UNPRICED = '港供件和工时尚未报价。'                                    # E325-02: one reason line for a5p and b4, beside the greyed 确认彻修
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art'); EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
# ---------------------------------------------------------------- the four-wheel robot (MAIN324), accepted P1 renders: stowed (F = 1) while it
# travels or stands by, deployed (就绪) at the console while it waits for the captain - the arm stays in until the repair starts (ArtRequests
# 待办 · 折叠轮机员的检修作业动画), so no arm-out pose is drawn here. The Shipping console capture (patch1080 a6c1fb8e) shows only the mast.
ROBOT = {'fold': (os.path.join(GA, 'ART-GP-006-ROBOT-engineer-v1', 'staging-p1', 'previews', 'P1-1-robot-overview.png'), (1500, 440, 1840, 880)),
         'station': (os.path.join(GA, 'ART-GP-006-ROBOT-engineer-v1', 'staging-p1', 'previews', 'P1-1-robot-overview.png'), (220, 300, 560, 930))}
IMG, IMGSRC = {}, {}
for k, (p, box) in ROBOT.items():
    im = Image.open(p).convert('RGB').crop(box); im = im.resize((int(round(im.size[0] * 300 / im.size[1])), 300), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'PNG')
    IMG[k] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode('ascii'); IMGSRC[k] = {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p), 'crop': box}
# ---------------------------------------------------------------- states
B = None                                                                     # a blank (undecided) money cell
CAB = lambda have, delta=0: {'slots': 2, 'have': have, 'delta': delta}       # cabinet glyph: two places; delta +1 = buying, -1 = taking
NAV_RELAY = [['交易', 1], ['委托', 2], ['升级', 3], ['船员', 4], ['账本', 5], ['补给', 6]]
NAV_HAVEN = [['交易', 1], ['委托', 2], ['升级', 3], ['船员', 4], ['账本', 5], ['委托加工', ''], ['补给', 6], ['船坞', 7]]
DEVICES = lambda drive, warn: [{'k': '冷却泵组', 'v': '正常'}, {'k': '推进', 'v': drive, 'cls': 'warn' if warn else ''}, {'k': '冷藏货柜', 'v': '正常'}]
S = {}
# A 带件 ---------------------------------------------------------------------------------------------------------------------------
S['a1'] = {'tab': 'F2', 'port': '远望站', 'nav': NAV_RELAY, 'navOn': '补给',
           'mid': {'h': '补给', 'list': [{'k': '泵芯', 'cab': CAB(1), 'v': '1 / 2'}, {'k': '抢修包', 'cab': CAB(1), 'v': '1 / 2', 'sel': True}]},
           'right': {'h': '抢修包', 'rows': [{'k': '购入', 'cab': CAB(1, +1), 'v': '1 → 2 / 2', 'cls': 'buy'}, {'k': '价格', 'money': B, 'cls': 'inv'}, {'k': '购买后余额', 'v': '80 CR'}],
                     'btns': [{'t': '确认购买', 'pri': True, 'go': 'a2'}, {'t': '取消报价', 'go': 'a0'}]}}
S['a0'] = {'tab': 'F2', 'port': '远望站', 'nav': NAV_RELAY, 'navOn': '补给',
           'mid': S['a1']['mid'], 'right': {'h': '抢修包', 'rows': [{'k': '柜内', 'cab': CAB(1), 'v': '1 / 2'}], 'btns': [{'t': '查看价格', 'pri': True, 'go': 'a1'}]}}
S['a2'] = {'tab': 'F2', 'port': '远望站', 'nav': NAV_RELAY, 'navOn': '补给', 'toast': {'t': '抢修包已购入。'},
           'mid': {'h': '补给', 'list': [{'k': '泵芯', 'cab': CAB(1), 'v': '1 / 2'}, {'k': '抢修包', 'cab': CAB(2), 'v': '2 / 2', 'sel': True}]},
           'right': {'h': '抢修包', 'rows': [{'k': '柜内', 'cab': CAB(2), 'v': '2 / 2'}], 'msg': '备件柜已满。', 'btns': [{'t': '查看价格', 'pri': True, 'en': False}]},
           'next': 'a3', 'nextLabel': '启航 → 左推进中弹，轮机员到岗'}
S['a3'] = {'tab': 'F3', 'flight': True, 'nav': [['维修', '']], 'navOn': '维修', 'mid': {'h': '设备', 'rows': DEVICES('左推 39%', True)},
           'right': {'h': '左推进', 'robot': 'station', 'sub': '轮机员到岗 · 等待授权',
                     'rows': [{'k': '出力', 'v': '39% → 约 69%'}, {'k': '领用', 'cab': CAB(2, -1), 'v': '抢修包 ×1　2 → 1 / 2', 'cls': 'use'}],
                     'btns': [{'t': '授权使用抢修件', 'pri': True, 'go': 'a4'}, {'t': '接手检修台', 'note': '船长接手的走法见 ART-COMBAT-06 推进舱抢修样板。'}]}}
S['a4'] = {'tab': 'F3', 'flight': True, 'nav': [['维修', '']], 'navOn': '维修', 'mid': {'h': '设备', 'rows': DEVICES('左推 69%', True)},
           'right': {'h': '左推进', 'robot': 'fold', 'sub': '左推进限功运行',
                     'rows': [{'k': '出力', 'v': '69%'}, {'k': '装甲破口', 'v': '进港彻修', 'cls': 'warn'}, {'k': '柜内', 'cab': CAB(1), 'v': '抢修包 1 / 2'}]},
           'next': 'a5', 'nextLabel': '抵达启明港，交付并卸货'}
QA = [{'k': '自备件', 'cab': CAB(1, -1), 'v': '抢修包 ×1　1 → 0 / 2', 'cls': 'use'}, {'k': '港供件', 'v': '不需要'}, {'k': '工时', 'money': B, 'cls': 'inv'},
      {'k': '合计', 'money': B, 'cls': 'inv'}, {'k': '修后余额', 'money': B}]
HAVEN_DMG = {'h': '船坞', 'sub': '检测结果', 'list': [{'k': '左推进机组', 'v': '限功 69%', 'cls': 'warn', 'sel': True}, {'k': '左推进舱装甲', 'v': '破口', 'cls': 'warn'}]}
S['a5'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '船坞', 'mid': HAVEN_DMG,
           'right': {'h': '彻修报价', 'rows': QA, 'btns': [{'t': '确认彻修', 'pri': True, 'go': 'a7', 'fail': 'a6'}, {'t': '改用港供件', 'go': 'a5p'}, {'t': '取消报价', 'go': 'a5c'}]}}
S['a5p'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '船坞', 'mid': HAVEN_DMG,
            'right': {'h': '彻修报价', 'rows': [{'k': '自备件', 'v': '不用'}, {'k': '港供件', 'money': B, 'cls': 'inv'}, {'k': '工时', 'money': B, 'cls': 'inv'}, {'k': '合计', 'money': B, 'cls': 'inv'},
                                              {'k': '修后余额', 'money': B}], 'msg': UNPRICED,
                      'btns': [{'t': '确认彻修', 'pri': True, 'en': False}, {'t': '改用自备件', 'go': 'a5'}, {'t': '取消报价', 'go': 'a5c'}]}}
S['a5c'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '船坞', 'mid': HAVEN_DMG,
            'right': {'h': '左推进机组', 'rows': [{'k': '出力', 'v': '69%', 'cls': 'warn'}, {'k': '装甲破口', 'v': '待修', 'cls': 'warn'}], 'btns': [{'t': '查看报价', 'pri': True, 'go': 'a5'}]}}
S['a6'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '船坞', 'mid': HAVEN_DMG, 'toast': {'t': '彻修未保存，余额、备件和船况未变。', 'bad': True},
           'right': {'h': '彻修报价', 'rows': QA, 'btns': [{'t': '重试彻修', 'pri': True, 'go': 'a7'}, {'t': '改用港供件', 'go': 'a5p'}, {'t': '取消报价', 'go': 'a5c'}]}}
S['a7'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '船坞', 'toast': {'t': '左推进已彻修。'},
           'mid': {'h': '船坞', 'sub': '检测结果', 'list': [{'k': '左推进机组', 'v': '正常', 'sel': True}, {'k': '左推进舱装甲', 'v': '完好'}]},
           'right': {'h': '左推进', 'rows': [{'k': '出力', 'v': '100%'}, {'k': '装甲', 'v': '完好'}, {'k': '柜内', 'cab': CAB(0), 'v': '抢修包 0 / 2'}]}, 'navGo': {'委托': 'a8', '补给': 'a9'}}
S['a8'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '委托',
           'mid': {'h': '委托', 'head': ['可选委托', '货量 / 上限 CR'], 'list': [{'k': 'BR-004 医疗专送', 'v': '4 U　830', 'sel': True}]},
           'right': {'h': 'BR-004 医疗专送', 'rows': [{'k': '去向', 'v': '启明港'}, {'k': '货量', 'v': '4 U'}, {'k': '已结算净收入', 'v': '830 CR'}],
                     'btns': [{'t': '查看新订单', 'pri': True, 'note': '查看新订单 → 现装委托页接单、一键装货（MAIN312 / 313 样板）。'}]}, 'navGo': {'船坞': 'a7', '补给': 'a9'}}
S['a9'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '补给',
           'mid': {'h': '补给', 'list': [{'k': '泵芯', 'cab': CAB(1), 'v': '1 / 2'}, {'k': '抢修包', 'cab': CAB(0), 'v': '0 / 2', 'sel': True}]},
           'right': {'h': '抢修包', 'rows': [{'k': '柜内', 'cab': CAB(0), 'v': '0 / 2'}], 'btns': [{'t': '查看价格', 'pri': True, 'note': '补件报价同远望站（价格未定）。'}]},
           'navGo': {'船坞': 'a7', '委托': 'a8'}}
# B 带钱 ---------------------------------------------------------------------------------------------------------------------------
S['b1'] = {'tab': 'F2', 'port': '远望站', 'nav': NAV_RELAY, 'navOn': '补给',
           'mid': {'h': '补给', 'list': [{'k': '泵芯', 'cab': CAB(1), 'v': '1 / 2'}, {'k': '抢修包', 'cab': CAB(0), 'v': '0 / 2', 'sel': True}]},
           'right': {'h': '抢修包', 'rows': [{'k': '购入', 'cab': CAB(0, +1), 'v': '0 → 1 / 2', 'cls': 'buy'}, {'k': '价格', 'money': B, 'cls': 'inv'}, {'k': '购买后余额', 'money': B}],
                     'msg': '本航线有截击风险，柜内没有抢修包。', 'btns': [{'t': '确认购买', 'pri': True, 'note': '这份存档演示不买；买了之后的走法见「带件」分支。'}, {'t': '取消报价', 'go': 'b0'}]}}
S['b0'] = {'tab': 'F2', 'port': '远望站', 'nav': NAV_RELAY, 'navOn': '补给', 'mid': S['b1']['mid'],
           'right': {'h': '抢修包', 'rows': [{'k': '柜内', 'cab': CAB(0), 'v': '0 / 2'}], 'msg': '本航线有截击风险，柜内没有抢修包。', 'btns': [{'t': '查看价格', 'pri': True, 'go': 'b1'}]},
           'next': 'b2', 'nextLabel': '不买，启航 → 左推进中弹，轮机员到岗'}
S['b2'] = {'tab': 'F3', 'flight': True, 'nav': [['维修', '']], 'navOn': '维修', 'mid': {'h': '设备', 'rows': DEVICES('左推 39%', True)},
           'right': {'h': '左推进', 'robot': 'station', 'sub': '轮机员到岗 · 等待授权',
                     'rows': [{'k': '出力', 'v': '39%', 'cls': 'warn'}, {'k': '柜内', 'cab': CAB(0), 'v': '抢修包 0 / 2', 'cls': 'bad'}],
                     'msg': '备件柜没有抢修包，航行中无法补买。',
                     'btns': [{'t': '授权使用抢修件', 'en': False}, {'t': '配平推力', 'pri': True, 'go': 'b3'},
                              {'t': '就近返港', 'note': '先配平：不配平时推力差让船一直偏转（ART-COMBAT-06：横偏 569 m，错过接应）。'}]}}
S['b3'] = {'tab': 'F3', 'flight': True, 'nav': [['维修', '']], 'navOn': '维修', 'mid': {'h': '设备', 'rows': DEVICES('左推 39%', True)},
           'right': {'h': '左推进', 'robot': 'fold', 'sub': '左推进受损 · 已配平',
                     'rows': [{'k': '出力', 'v': '39%', 'cls': 'warn'}, {'k': '柜内', 'cab': CAB(0), 'v': '抢修包 0 / 2'}],
                     'btns': [{'t': '就近返港', 'pri': True, 'go': 'b4'}]}}
HAVEN_DMG_B = {'h': '船坞', 'sub': '检测结果', 'list': [{'k': '左推进机组', 'v': '受损 39%', 'cls': 'warn', 'sel': True}, {'k': '左推进舱装甲', 'v': '破口', 'cls': 'warn'}]}
# E325-02: with no 港供件 / 工时 quote the confirm is greyed exactly as in a5p (click and Enter submit nothing); cancel leaves the quote
S['b4'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '船坞', 'mid': HAVEN_DMG_B,
           'right': {'h': '彻修报价', 'rows': [{'k': '自备件', 'v': '柜内无件'}, {'k': '港供件', 'money': B, 'cls': 'inv'}, {'k': '工时', 'money': B, 'cls': 'inv'}, {'k': '合计', 'money': B, 'cls': 'inv'},
                                             {'k': '修后余额', 'money': B}], 'msg': UNPRICED,
                     'btns': [{'t': '确认彻修', 'pri': True, 'en': False}, {'t': '取消报价', 'go': 'b4c'}]}}
S['b4c'] = {'tab': 'F2', 'port': '启明港', 'nav': NAV_HAVEN, 'navOn': '船坞', 'mid': HAVEN_DMG_B,
            'right': {'h': '左推进机组', 'rows': [{'k': '出力', 'v': '39%', 'cls': 'warn'}, {'k': '装甲破口', 'v': '待修', 'cls': 'warn'}], 'btns': [{'t': '查看报价', 'pri': True, 'go': 'b4'}]}}
FLOW = {'A': ['a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 'a8'], 'B': ['b1', 'b0', 'b2', 'b3', 'b4', 'b4c']}
PLAYER = ['a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7', 'a8', 'b1', 'b2', 'b3', 'b4']        # the unannotated player images (720p + 1080p each)
START = {'A': 'a1', 'B': 'b1'}
D = {'states': S, 'flow': FLOW, 'player': PLAYER, 'start': START, 'robot': IMG}
FACTS = {'robot': IMGSRC,
         'numbers': {'wage': ['Plugins/WayfarerRuntime/Public/WayfarerEngineer.h:8 Wage=80; reserved at departure (WayfarerEngineer.cpp)', 80],
                     'br004Net': ['Private/WayfarerMedical315.inl:47 BR-004 bill net 830', 830],
                     'bStart': ['ART-UI-07-refit-voyage-v1 staging-p0 (Business313 720p accepted, insulation Mk.1)', 2233],
                     'drive': ['ART-COMBAT-06 staging-p0 / Shipping patch1080 3ef6fab8: port 38.84 % → 0 → 69.42 %', [0.3884, 0.0, 0.6942]],
                     'cabinet': ['Docs/舰载武器与防护.md:60-69 (MAIN323 post-review draft): new ship 1 泵芯 + 1 抢修包, two places each, 「泵芯 1/2」「抢修包 0/2」', 2]}}
os.makedirs(W, exist_ok=True)
json.dump({**D, 'facts': FACTS}, open(os.path.join(W, 'dr.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
FONTS = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts'); b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode('ascii')
faces = ''.join('@font-face{font-family:"Barlow SC";font-weight:%d;font-style:normal;src:url(data:font/ttf;base64,%s) format("truetype")}\n' % (w, b64(os.path.join(FONTS, n)))
                for w, n in ((400, 'BarlowSemiCondensed-Regular.ttf'), (600, 'BarlowSemiCondensed-SemiBold.ttf')))
html = open(os.path.join(SRC, 'dr.template.html'), encoding='utf-8').read()
for k in ('/*@FONTS@*/', '/*@DATA@*/{}'): assert html.count(k) == 1, k
html = html.replace('/*@FONTS@*/', faces).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))
open(os.path.join(W, 'dr-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
print('DR_BUILD states', len(S), 'player', len(PLAYER), '%.2f MB' % (os.path.getsize(os.path.join(W, 'dr-sample.html')) / 1e6))
