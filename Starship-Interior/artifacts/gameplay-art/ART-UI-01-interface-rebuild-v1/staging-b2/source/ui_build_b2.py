# ART-UI-01 batch 2 builder (CPU only): operation pages, device screens and repair flow, signs, modals.
# Reads the runtime source, existing screenshots and the v132 signage list read-only. Writes into <out>:
#   copy/copy-table-b2.*, copy/sign-copy-b2.*, data/data-mapping-b2.*, data/interface-requests-b2.json, reports/string-inventory.*,
#   source/pages/*.svg, source/devices/<state>/<device>.svg, source/modals/*.svg, layout-b2.json, previews/UI01B2-*.png
# Usage: python ui_build_b2.py <source dir> <out dir> <游戏 root>
import sys, os, json, csv, re, math, shutil
import numpy as np
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True                    # no __pycache__ next to the sources (or inside a frozen package)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, ui_inventory as INV, ui_pages as P, ui_devices as DV
import ui_build as B1

CAPTION = B1.CAPTION
SIGN_KEEP = {'KESTREL', 'FREIGHT', 'POWER', 'THERMAL'}   # exterior livery: ship name and registration
SIGN_OVERRIDE = {
    'MANEUVER / AUX': '机动 / 辅助', 'COMMS / SYSTEMS': '通信 / 系统', 'HOME\nORBIT 07': '母港\n轨道 07', 'GALLEY / 01': '厨房 01',
    'PERSONAL / 01': '个人柜 01', '01 / AIRLOCK': '01 气闸', 'TRADE & CONTRACTS': '（删除此行）', 'CARGO CONTROL': '（删除此行）',
    'AIR & WATER': '（删除此行）', 'SPARES INVENTORY': '（删除此行）', 'ENGINEERING': '（删除此行）', 'CREW JOURNAL': '（删除此行）',
    'C-02 SERVICE': 'C-02', '系统诊断': '系统诊断台', 'C-02 / ONLINE': 'C-02 · 正常',
}
CODE = re.compile(r'^(\d{1,3}|[A-Z]{1,3}\d{0,3}|K[–-]?0?1|C-02|PWR|DC|[A-Z]\d{2})$')


def sign_convert(short, sid):
    if short.startswith('（'):
        return short, '已在 v132 退役或删除'
    if short in SIGN_OVERRIDE:
        return SIGN_OVERRIDE[short], '纯英文牌给中文'
    if any(k in short for k in SIGN_KEEP) and not re.search(r'[一-鿿]', short):
        return short, '外部涂装（船名 / 注册号），保留'
    out = []
    for ln in short.split('\n'):
        if not re.search(r'[A-Za-z]{2,}', ln):
            out.append(ln)                     # no English word (货位 0 / 24 U, K01 / 24): keep the line as is
            continue
        parts = [p.strip() for p in re.split(r'\s+/\s+', ln)]
        cjk = [p for p in parts if re.search(r'[一-鿿]', p)]
        codes = []
        for p in parts:
            if re.search(r'[一-鿿]', p):
                continue
            toks = p.split()
            if CODE.match(p) or all(CODE.match(t) for t in toks):
                codes.append(p)
            elif toks and CODE.match(toks[-1]) and len(toks) > 1:
                codes.append(toks[-1])         # FILTER A -> A, SEAT 01 -> 01
        if cjk:
            line = ' / '.join(cjk)
            if codes and not all(c in line for c in codes):
                line += ' ' + ' '.join(codes)
            out.append(line)
        elif codes:
            if all(CODE.match(c) for c in codes) and len(codes) == len(parts):
                out.append(' / '.join(codes))   # K01 / 24, PWR / 8: equipment codes stay
            elif out:
                out[-1] += ' ' + ' '.join(codes)
            else:
                out.append(' '.join(codes))
    new = '\n'.join(out)
    return (new if new else short), ('只留中文与编号' if new != short else '不变')


def tables(src, out, inv, root):
    rows = json.load(open(os.path.join(src, 'ui_copy_b2.json'), encoding='utf-8'))['rows']
    texts = [r for r in inv['rows'] if not r['surface'].startswith('impl.')]   # Codex's generated copy table is not an old-text source
    # English-only player-visible literals (sign states such as ONLINE / FAULT) are not in the Chinese inventory: look them up in the source
    rt = os.path.join(root, 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private')
    srcs = {}
    for fn in os.listdir(rt):
        if fn.endswith(('.cpp', '.h', '.inl')) and 'Audit' not in fn and 'Commandlet' not in fn and '225' not in fn:
            srcs[fn] = open(os.path.join(rt, fn), encoding='utf-8', errors='replace').read().split('\n')
    res = []
    for rid, surf, scene, old, new, fields, note in rows:
        refs = []
        if old:
            refs = ['%s:%d' % (r['file'].split('/')[-1], r['line']) for r in texts if r['text'] == old]
            if not refs:
                refs = ['%s:%d' % (r['file'].split('/')[-1], r['line']) for r in texts if len(r['text']) >= 2 and (old in r['text'] or (len(r['text']) >= 4 and r['text'] in old))]
            if not refs and not re.search(r'[一-鿿]', old):
                lit = 'TEXT("%s")' % old
                refs = ['%s:%d' % (fn, i + 1) for fn, lines in srcs.items() for i, ln in enumerate(lines) if lit in ln]
        res.append({'id': rid, 'surface': surf, 'scene': scene, 'old': old, 'new': new, 'fields': fields, 'note': note, 'source': refs[:4], 'resolved': bool(refs) or not old})
    os.makedirs(os.path.join(out, 'copy'), exist_ok=True)
    json.dump({'note': 'Batch 2 copy table; source = file:line of the old literal in the current runtime (read only).', 'rows': res},
              open(os.path.join(out, 'copy', 'copy-table-b2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'copy', 'copy-table-b2.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh); w.writerow(['稳定ID', '界面', '场景', '旧文', '新文', '动态字段', '说明', '旧文来源'])
        for r in res:
            w.writerow([r['id'], r['surface'], r['scene'], r['old'], r['new'], ' '.join(r['fields']), r['note'], ' '.join(r['source'])])
    # static signs (meshes / Label3D) from the v132 signage list
    sg_path = os.path.join(root, 'Starship-Interior/artifacts/freight-art-v132/staging/signage/signage-copy.json')
    sg = json.load(open(sg_path, encoding='utf-8'))
    srows = []
    for lab in sg['labels']:
        new, why = sign_convert(lab['short'], lab['id'])
        how = '不需改动' if new == lab['short'] else ('运行时隐藏该文字节点' if new.startswith('（') else '需重出标牌网格（文字烘焙在牌面）' if 'SIGN_' in lab.get('implementedBy', '') else '改运行时文字或 Label3D')
        srows.append({'id': 'sign.static.' + lab['id'], 'part': lab['id'], 'v132': lab['short'], 'new': new, 'rule': why, 'how': how, 'v132ImplementedBy': lab.get('implementedBy', '')})
    json.dump({'note': 'Static signs: v132 short text → new text. Rule: Chinese name or number only; English kept only for equipment codes and the exterior ship name / registration. Source: freight-art-v132 signage-copy.json (read only).',
               'source': {'path': 'Starship-Interior/artifacts/freight-art-v132/staging/signage/signage-copy.json', 'sha256': U.sha(sg_path)}, 'rows': srows},
              open(os.path.join(out, 'copy', 'sign-copy-b2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'copy', 'sign-copy-b2.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh); w.writerow(['稳定ID', '部件', 'v132 牌面', '新牌面', '规则', '改法'])
        for r in srows:
            w.writerow([r['id'], r['part'], r['v132'], r['new'], r['rule'], r['how']])
    d = json.load(open(os.path.join(src, 'ui_data_b2.json'), encoding='utf-8'))
    os.makedirs(os.path.join(out, 'data'), exist_ok=True)
    with open(os.path.join(out, 'data', 'data-mapping-b2.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh); w.writerow(['字段', '界面', '显示名', '现有来源', '状态', '显示条件', '刷新', '异常显示'])
        for r in d['fields']:
            w.writerow(r)
    json.dump(d, open(os.path.join(out, 'data', 'data-mapping-b2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'Batch 2 interface requests (continue IF-01…IF-10 of batch 1).', 'interfaces': d['interfaces']},
              open(os.path.join(out, 'data', 'interface-requests-b2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return {r['id']: r['new'] for r in res}, res, srows


def write_svg(path, dl, w, h, title, hrefs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write(
        D.to_svg([dict(p, path=hrefs.get(p.get('path'), p.get('path'))) if p['k'] == 'image' else p for p in dl], w, h, title))


def main(src, out, root):
    spec, icons, reused, idx = U.load(src, root)
    s2 = json.load(open(os.path.join(src, 'ui_spec_b2.json'), encoding='utf-8'))
    C = S.Ctx(spec['tokens'], icons)
    for sub in ('reports', 'previews'):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    rt = os.path.join(root, 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime')
    INV.main(rt, os.path.join(out, 'reports', 'string-inventory.json'), os.path.join(out, 'reports', 'string-inventory.csv'))
    inv = json.load(open(os.path.join(out, 'reports', 'string-inventory.json'), encoding='utf-8'))
    copy1 = {r[0]: r[4] for r in json.load(open(os.path.join(src, 'ui_copy_b1.json'), encoding='utf-8'))['rows']}
    copy, rows, srows = tables(src, out, inv, root)
    allc = dict(copy1); allc.update(copy)
    hrefs = {p: 'reuse://' + k for k, p in icons.items()}
    log, boxes = [], {}

    # operation pages on real captures (old HUD removed), with the batch-1 situation line and strip
    for pid, p in s2['pages'].items():
        bg, rects = B1.background(root, p['bg'])
        W, H = 1920, 1080
        fn = P.PAGES[pid]
        pdl, pr = fn(C, W - 32 - 380, 32, p, allc)
        sit = ('location', (copy1['hud.sit.landed'] if p.get('landed') else copy1['hud.sit.docked']).format(port=p['port']))
        sdl, sh = Hd.situation(C, 32, 32, sit, None)
        st = {'view': 'pilot_external', 'mode': None}
        tdl, tr = Hd.strip(C, W / 2, H - 32, st, [('Tab', '详情')], False)
        dl = sdl + tdl + pdl
        write_svg(os.path.join(out, 'source', 'pages', pid + '.svg'), pdl, W, H, '%s (Slate units, right column)' % p['title'], hrefs)
        comp = bg.convert('RGBA'); comp.alpha_composite(D.render(dl, W, H, 1.0))
        boxes[pid] = {'page': pr, 'situation': [32, 32, 392, 32 + sh], 'strip': tr}
        name = 'UI01B2-page-%s.png' % pid
        B1.caption(comp, [CAPTION + '　%s' % p['title'],
                          '背景只读：%s；原 HUD 区域已用周边像素平滑填补，不是实拍内容。' % B1.SHOTS[p['bg']],
                          '数值：%s；港口、委托、货品名称取自运行时目录。文字由运行时填充。' % ('余额取自截图，其余为演示数据' if p.get('values') else '演示数据')]).save(os.path.join(out, 'previews', name), optimize=True)
        log.append({'sheet': name, 'kind': 'page', 'page': pid, 'background': B1.SHOTS[p['bg']]})
        print('page', name, [round(v) for v in pr])
    # tallest page at the three resolutions
    p = s2['pages']['orders']; bg, _ = B1.background(root, p['bg'])
    for (W, H) in ((2560, 1440), (3440, 1440)):
        dpi = H / 1080.0; Ws = W / dpi
        pdl, pr = P.orders(C, Ws - 32 - 380, 32, p, allc)
        sdl, sh = Hd.situation(C, 32, 32, ('location', copy1['hud.sit.landed'].format(port=p['port'])), None)
        tdl, tr = Hd.strip(C, Ws / 2, 1080 - 32, {'view': 'pilot_external', 'mode': None}, [('Tab', '详情')], False)
        if W == 3440:
            base = bg.resize((2560, 1440), Image.LANCZOS)
            canvas = Image.new('RGB', (3440, 1440)); canvas.paste(base, (440, 0))
            left = base.crop((0, 0, 1, 1440)).resize((440, 1440)); right = base.crop((2559, 0, 2560, 1440)).resize((440, 1440))
            canvas.paste(left, (0, 0)); canvas.paste(right, (3000, 0))
            dd = ImageDraw.Draw(canvas)
            for k in range(-1440, 3440 + 1440, 28):
                dd.line([(k, 0), (k + 1440, 1440)], fill=(70, 84, 88), width=1)
            canvas.paste(base, (440, 0))
            bgr = canvas
        else:
            bgr = bg.resize((W, H), Image.LANCZOS)
        comp = bgr.convert('RGBA'); comp.alpha_composite(D.render(sdl + tdl + pdl, Ws, 1080, dpi))
        boxes['orders@%dx%d' % (W, H)] = {'page': pr, 'situation': [32, 32, 392, 32 + sh], 'strip': tr}
        name = 'UI01B2-layout-orders-%dx%d.png' % (W, H)
        B1.caption(comp, [CAPTION + '　委托页布局 %dx%d（DPI %.3f，Slate %g×1080）' % (W, H, dpi, Ws),
                          '背景只读：%s；原 HUD 已平滑填补%s。' % (B1.SHOTS[p['bg']], '；左右两条 440 px 斜纹带为超宽延展的合成画面（拉伸边缘列）' if W == 3440 else '')]).save(os.path.join(out, 'previews', name), optimize=True)
        log.append({'sheet': name, 'kind': 'layout', 'page': 'orders', 'resolution': [W, H]})
    # modals
    for mid, fn in (('journal', P.journal), ('report', P.report), ('startup', P.startup)):
        bg, _ = B1.background(root, 'stellar-11-04')
        dl, r = fn(C, 1920, 1080, allc)
        write_svg(os.path.join(out, 'source', 'modals', mid + '.svg'), dl, 1920, 1080, 'modal %s' % mid, hrefs)
        comp = bg.convert('RGBA'); comp.alpha_composite(D.render(dl, 1920, 1080, 1.0))
        boxes['modal.' + mid] = {'modal': r}
        name = 'UI01B2-modal-%s.png' % mid
        note = {'journal': '背景只读：%s（原 HUD 已平滑填补）；日志与结算内容为演示数据。' % B1.SHOTS['stellar-11-04'],
                'report': '背景只读：%s（原 HUD 已平滑填补）；输入框里的灰字是占位示例。' % B1.SHOTS['stellar-11-04'],
                'startup': '纯色底（启动失败时没有场景可显示）；错误代码 CABIN-BIND 为演示，正式代码表见 IF-13。'}[mid]
        B1.caption(comp, [CAPTION + '　%s' % {'journal': '日志（J）', 'report': '报告问题（F8）', 'startup': '启动错误'}[mid], note]).save(os.path.join(out, 'previews', name), optimize=True)
        log.append({'sheet': name, 'kind': 'modal', 'modal': mid})

    # device screens: SVG per state and device, boards
    dls = {}
    shots = {}
    for st, s in s2['devices'].items():
        for key in ('cargo', 'life', 'equipment', 'engineering', 'pump'):
            if key not in s:
                continue
            dl = DV.BUILDERS[key](C, s)
            dls[(st, key)] = dl
            write_svg(os.path.join(out, 'source', 'devices', st, key + '.svg'), dl, 1024, 512, '%s · %s' % (DV.TITLES[key], s['title']), hrefs)
            shots[(st, key)] = D.render(dl, 1024, 512, 0.5).convert('RGB')

    def board(name, title, rows_, cols, note):
        cw, ch, lab = 512, 256, 40
        Bd = Image.new('RGB', (40 + len(cols) * (cw + 16), 70 + len(rows_) * (ch + lab)), (13, 20, 24))
        d = ImageDraw.Draw(Bd)
        d.text((20, 18), title, font=D.font('medium', 24), fill=(232, 239, 236))
        for j, k in enumerate(cols):
            d.text((20 + j * (cw + 16), 52), DV.TITLES[k], font=D.font('regular', 16), fill=(169, 188, 186))
        for i, st in enumerate(rows_):
            y = 70 + i * (ch + lab)
            d.text((20, y + 4), '%d. %s' % (i + 1, s2['devices'][st]['title']), font=D.font('medium', 18), fill=(232, 239, 236))
            for j, k in enumerate(cols):
                if (st, k) in shots:
                    Bd.paste(shots[(st, k)], (20 + j * (cw + 16), y + 30))
        img = B1.caption(Bd, [CAPTION + '　' + title, note, '设备屏为 1024×512 控件像素（现有 31.4×16.1 cm 文字平面）；演示数据；状态和可执行操作来自现有维修规则。'])
        img.save(os.path.join(out, 'previews', name), optimize=True)
        log.append({'sheet': name, 'kind': 'devices'})
        print('board', name)
    board('UI01B2-devices-normal.png', '设备屏 · 停靠常态与出航检查', ['normal', 'checks'], ['cargo', 'life', 'equipment', 'engineering', 'pump'],
          '生命保障与系统诊断不再显示游戏未模拟的固定读数（101 kPa、48 V / 92%），只显示出航检查是否完成。')
    board('UI01B2-repair-pump.png', '维修流程 · 冷却泵', ['r0_fault', 'r1_choice', 'r2_isolated', 'r2_spare', 'r3_retest', 'r4_done'], ['engineering', 'pump', 'equipment', 'cargo'],
          '每块屏只讲当地设备：系统诊断台给原因和下一步，泵组只管换泵芯，备件柜只管领取；费用写在操作右侧，不藏进名称。')
    board('UI01B2-repair-options.png', '维修流程 · 风机、旁路、暂缓', ['fan', 'r1_bypass', 'deferred'], ['engineering', 'pump', 'cargo'],
          '旁路的代价（推进上限 100 m/s）与暂缓的后果（继续升温、货损）在设备屏和警示条上都可见。')
    # before / after for terminals
    cmp_states = [('r1_choice', 'engineering'), ('normal', 'life'), ('r2_isolated', 'equipment'), ('r2_isolated', 'pump')]
    Bc = Image.new('RGB', (40 + 2 * 528, 70 + len(cmp_states) * 296), (13, 20, 24)); d = ImageDraw.Draw(Bc)
    d.text((20, 18), '设备屏 · 现状（近似复原）与新版', font=D.font('medium', 24), fill=(232, 239, 236))
    for i, (st, k) in enumerate(cmp_states):
        y = 60 + i * 296
        d.text((20, y), '%s · %s' % (DV.TITLES[k], s2['devices'][st]['title']), font=D.font('regular', 16), fill=(169, 188, 186))
        old = D.render(S.old_screen(DV.old_lines(k, s2['devices'][st])), 1024, 512, 0.5).convert('RGB')
        Bc.paste(old, (20, y + 24)); Bc.paste(shots[(st, k)], (548, y + 24))
    B1.caption(Bc, [CAPTION + '　设备屏新旧对照', '左：按当前 WFView::Terminal 输出与控件规则（9 行 ScaleToFit）近似复原；右：新版。演示数据。']).save(os.path.join(out, 'previews', 'UI01B2-devices-before-after.png'), optimize=True)
    log.append({'sheet': 'UI01B2-devices-before-after.png', 'kind': 'devices'})
    # standing distance: terminal at 70 cm on a 1080p view
    T = s2['terminal']
    wpx = T['widthCm'] / T['viewCm'] * B1.F1080
    Bs = Image.new('RGB', (int(wpx * 2 + 120), int(wpx / 2 + 120)), (24, 30, 32)); d = ImageDraw.Draw(Bs)
    d.text((40, 20), '系统诊断台 · %.1f×%.1f cm · 视距 %d cm（终端模式站立，假设值）' % (T['widthCm'], T['heightCm'], T['viewCm']), font=D.font('medium', 18), fill=(232, 239, 236))
    old = D.render(S.old_screen(DV.old_lines('engineering', s2['devices']['r1_choice'])), 1024, 512, 1.0).convert('RGB').resize((int(wpx), int(wpx / 2)), Image.LANCZOS)
    new = D.render(dls[('r1_choice', 'engineering')], 1024, 512, 1.0).convert('RGB').resize((int(wpx), int(wpx / 2)), Image.LANCZOS)
    Bs.paste(old, (40, 56)); Bs.paste(new, (80 + int(wpx), 56))
    B1.caption(Bs, [CAPTION + '　设备屏站立视距对照', '左：现状（近似复原）；右：新版。按 1920×1080 画面中的实际视角大小绘制，未放大。']).save(os.path.join(out, 'previews', 'UI01B2-device-distance.png'), optimize=True)
    log.append({'sheet': 'UI01B2-device-distance.png', 'kind': 'devices'})
    # cargo-bay runtime signs: old / new tiles
    tiles = [('C-02 / FAULT', allc['sign.cargo.pump'].format(state=allc['sign.cargo.pump_fault'])), ('CTRL / A · CHECK C-02', allc['sign.cargo.controller'].format(id='A', state=allc['sign.cargo.controller_check'])),
             ('冷链 · 5.2°C', allc['sign.cargo.cold'].format(temperature='5.2')), ('航道 / TRANSIT', allc['sign.hangar.transit']), ('仓库 / CARGO', allc['sign.hangar.cargo']),
             ('食品与备件运输\nE 货运服务\nV 经营界面', allc['sign.surface.agri_sub'])]
    Bt = Image.new('RGB', (40 + 2 * 520, 70 + len(tiles) * 130), (13, 20, 24)); d = ImageDraw.Draw(Bt)
    d.text((20, 18), '运行时标牌与机库 / 地表港标牌：现状与新版', font=D.font('medium', 24), fill=(232, 239, 236))
    for i, (o, n) in enumerate(tiles):
        y = 64 + i * 130
        for j, t in enumerate((o, n)):
            x = 20 + j * 520
            d.rectangle([x, y, x + 500, y + 116], fill=(32, 44, 48), outline=(64, 84, 90))
            for k, ln in enumerate(t.split('\n')):
                d.text((x + 16, y + 14 + k * 32), ln, font=D.font('medium', 26), fill=(201, 215, 215))
    B1.caption(Bt, [CAPTION + '　标牌用词', '左：现状；右：新版。静态标牌完整对照见 copy/sign-copy-b2.csv（%d 块）。' % len(srows)]).save(os.path.join(out, 'previews', 'UI01B2-signs.png'), optimize=True)
    log.append({'sheet': 'UI01B2-signs.png', 'kind': 'signs'})

    # legibility of terminals at the standing distance
    th = spec['seat']['legibility1080']
    leg = []
    factor = (T['heightCm'] / 512.0) / T['viewCm'] * B1.F1080
    for (st, key), dl in dls.items():
        for p in dl:
            if p['k'] == 'text' and p['s'].strip():
                role = 'primary' if p.get('field') in ('device.cargo', 'device.cold', 'device.repair', 'device.header', 'device.spare', 'device.checks') else ('secondary' if p['weight'] != 'regular' else 'label')
                leg.append({'state': st, 'device': key, 'size': p['size'], 'role': role, 'px1080': round(p['size'] * factor, 1), 'text': p['s'][:14]})
    json.dump({'note': 'Terminal text em height on a 1920x1080 view at %d cm (assumed terminal viewing distance).' % T['viewCm'], 'factor': factor, 'thresholds': th, 'rows': leg},
              open(os.path.join(out, 'reports', 'legibility-b2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    layout = {
        'id': s2['id'], 'title': s2['title'], 'candidateOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
        'units': {'pages': 'Slate units, right column 380 wide (same as batch 1)', 'devices': '1024x512 widget px on the 31.4x16.1 cm terminal planes'},
        'pageBoxes': boxes, 'terminal': s2['terminal'], 'pages': {k: {'title': v['title'], 'background': v['bg']} for k, v in s2['pages'].items()},
        'deviceStates': {k: v['title'] for k, v in s2['devices'].items()}, 'devices': list(DV.TITLES),
        'rules': {'actions': 'numbered 1–3 per screen; cost or limit in a right-hand tag; disabled actions show the reason instead of the tag',
                  'status': 'header chip = device state (shape + colour); cause and next step are separate lines; nothing the game does not simulate',
                  'signs': 'Chinese name or number; English only for equipment codes and the exterior ship name / registration; no key hints on signs'},
        'copy': 'copy/copy-table-b2.json', 'signs': 'copy/sign-copy-b2.json', 'data': 'data/data-mapping-b2.json', 'interfaces': 'data/interface-requests-b2.json',
        'batch1': 'staging-b1 (SHA256SUMS 2d967446…); tokens, fonts, HUD and textures unchanged',
    }
    json.dump(layout, open(os.path.join(out, 'layout-b2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'Icons this batch uses but does not draw (read only).', 'gp007Index': idx['gp007Index'], 'assets': reused},
              open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'CPU-composited design sheets (read-only captures). Not in-game acceptance.', 'sheets': log},
              open(os.path.join(out, 'reports', 'sheets-b2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(out, 'source'), exist_ok=True)
    for fn in sorted(os.listdir(src)):
        if fn.endswith(('.py', '.json')):
            shutil.copy2(os.path.join(src, fn), os.path.join(out, 'source', fn))
    print('build b2 ok:', len(log), 'sheets,', len(rows), 'copy rows,', len(srows), 'signs')


if __name__ == '__main__':
    main(*sys.argv[1:4])
