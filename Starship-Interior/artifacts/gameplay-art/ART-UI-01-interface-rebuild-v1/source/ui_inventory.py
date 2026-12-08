# ART-UI-01: inventory of every player-visible Chinese string literal in the Unreal runtime (read only).
# Each TEXT("...") containing CJK is recorded with file, line, the nearest enclosing function name and a surface class.
# Test-only code (*Audit*, *Commandlet*, *Fixture*) is counted separately and not listed as player-visible.
# Usage: python ui_inventory.py <WayfarerRuntime source dir> <out json> <out csv>
import sys, os, re, glob, json, csv

# every string literal (TEXT("...") or plain "..." inside Make({...}) data), not only TEXT()
LIT = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
CJK = re.compile(r'[·—…　-〿一-鿿＀-￯]')
FUNC = re.compile(r'(?:FString|FText|bool|void|int32|double|Map|TSharedRef<SWidget>|TArray<FString>|WFGuide::FSample|WFApproach::FSample)\s+(?:[A-Za-z_]\w*::)*([A-Za-z_]\w*)\s*\([^;{}]*\)\s*(?:const)?\s*\{')

# surface by file, refined by function / context (first match wins)
RULES = [
    ('WayfarerClientHUD.cpp', 'Hint', 'hud.prompt'),
    ('WayfarerClientHUD.cpp', 'KeyBar', 'hud.keys'),
    ('WayfarerClientHUD.cpp', 'BriefObjective', 'hud.situation'),
    ('WayfarerClientHUD.cpp', 'CompactSummary', 'hud.situation'),
    ('WayfarerClientHUD.cpp', 'Summary', 'hud.detail'),
    ('WayfarerClientHUD.cpp', 'StationName', 'glossary.station'),
    ('WayfarerClientHUD.cpp', 'ActionName', 'glossary.action'),
    ('WayfarerClientHUD.cpp', '', 'hud.panels'),
    ('WayfarerView.cpp', 'Instrument', 'screen.cockpit'),
    ('WayfarerView.cpp', 'Terminal', 'screen.device'),
    ('WayfarerView.cpp', 'Repair', 'screen.device'),
    ('WayfarerView.cpp', 'Manifest', 'page.journal'),
    ('WayfarerView.cpp', 'Receipt', 'page.journal'),
    ('WayfarerView.cpp', 'Station', 'glossary.station'),
    ('WayfarerView.cpp', 'Action', 'glossary.action'),
    ('WayfarerView.cpp', 'DepartureHint', 'page.route'),
    ('WayfarerView.cpp', 'Objective', 'hud.situation'),
    ('WayfarerView.cpp', '', 'hud.detail'),
    ('WayfarerCabinPresentation.cpp', '', 'screen.cargo_signs'),
    ('WayfarerApproachFeedback.cpp', '', 'flight.approach'),
    ('WayfarerNavigationGuide.cpp', '', 'flight.guide'),
    ('WayfarerGameplayStellar.cpp', '', 'flight.status'),
    ('WayfarerFlight.cpp', 'Status', 'flight.status'),
    ('WayfarerFlight.cpp', '', 'notice.flight'),
    ('WayfarerRoutePreview.cpp', '', 'page.route'),
    ('WayfarerViewTrade.cpp', 'RiskBrief', 'page.route'),
    ('WayfarerViewTrade.cpp', 'CoolingDecision', 'hud.detail'),
    ('WayfarerViewTrade.cpp', 'Ledger', 'page.ledger'),
    ('WayfarerViewTrade.cpp', '', 'page.market'),
    ('WayfarerTradePanel.cpp', '', 'page.market'),
    ('WayfarerTradeRoutes.cpp', '', 'page.market'),
    ('WayfarerViewBusiness.cpp', '', 'page.orders'),
    ('WayfarerViewSurface.cpp', '', 'page.orders'),
    ('WayfarerTransportChoices.cpp', '', 'page.orders'),
    ('WayfarerTransportSelection.cpp', '', 'page.orders'),
    ('WayfarerEngineer.cpp', '', 'page.crew'),
    ('WayfarerGameplayEngineer.cpp', '', 'page.crew'),
    ('WayfarerSessionEngineer.cpp', '', 'page.crew'),
    ('WayfarerCrew223.inl', '', 'page.crew'),
    ('WayfarerPlayer213.inl', '', 'page.crew'),
    ('WayfarerColdChain.cpp', '', 'notice.cold'),
    ('WayfarerHangarSigns.cpp', '', 'sign.hangar'),
    ('WayfarerSurfaceArt.cpp', '', 'sign.surface'),
    ('WayfarerCargoLabels.cpp', '', 'sign.cargo'),
    ('WayfarerCatalog.cpp', '', 'glossary.catalog'),
    ('WayfarerEconomy.cpp', '', 'glossary.catalog'),
    ('WayfarerRegion.cpp', '', 'page.orders'),
    ('WayfarerMining.cpp', '', 'page.market'),
    ('WayfarerAgriculture.cpp', '', 'page.market'),
    ('WayfarerIndustry.cpp', '', 'page.market'),
    ('WayfarerBugReports.cpp', '', 'modal.report'),
    ('WayfarerSaveStore.cpp', '', 'notice.save'),
    ('WayfarerGameRuntime.cpp', '', 'modal.startup_error'),
    ('WayfarerSession.cpp', '', 'notice.session'),
    ('WayfarerGameplay.cpp', '', 'notice.gameplay'),
    ('WayfarerCargo.cpp', '', 'notice.cargo'),
    ('WayfarerLighting.cpp', '', 'notice.gameplay'),
    ('WayfarerPackageTrade.cpp', '', 'notice.session'),
    ('WayfarerPackageStellar.cpp', '', 'notice.session'),
    # Codex MAIN225 implementation of ART-UI-01 batch 1 (generated copy table + new widgets): listed, not used as old-text sources
    ('WayfarerInterfaceCopy225.inl', '', 'impl.main225'),
    ('WayfarerInterface225.cpp', '', 'impl.main225'),
    ('WayfarerInstrument225.h', '', 'impl.main225'),
]
# batch 1 = driving and navigation path
BATCH1 = {'hud.prompt', 'hud.keys', 'hud.situation', 'hud.detail', 'screen.cockpit', 'flight.approach', 'flight.guide', 'flight.status',
          'notice.flight', 'page.route', 'glossary.station', 'glossary.action', 'notice.save'}


def classify(fname, func):
    for f, fn, surf in RULES:
        if f == fname and (not fn or fn == func):
            return surf
    return 'other'


def main(src, out_json, out_csv):
    rows, test_rows = [], 0
    for p in sorted(glob.glob(os.path.join(src, '**', '*'), recursive=True)):
        if not p.endswith(('.cpp', '.h', '.inl')):
            continue
        name = os.path.basename(p)
        text = open(p, encoding='utf-8', errors='replace').read()
        starts = [0] + [m.end() for m in re.finditer('\n', text)]
        funcs = [(m.start(), m.group(1)) for m in FUNC.finditer(text)]
        test = 'Audit' in name or 'Commandlet' in name or 'Fixture' in name
        for m in LIT.finditer(text):
            s = m.group(1)
            if not CJK.search(s):
                continue
            if test:
                test_rows += 1
                continue
            pos = m.start()
            line = sum(1 for st in starts if st <= pos)
            func = ''
            for fp, fn in funcs:
                if fp <= pos:
                    func = fn
                else:
                    break
            surf = classify(name, func)
            ctx = text[max(0, pos - 70):pos].replace('\n', ' ')
            rows.append({'file': 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/' + os.path.relpath(p, src).replace('\\', '/'),
                         'line': line, 'function': func, 'surface': surf, 'batch': 'b1' if surf in BATCH1 else 'b2',
                         'text': s.encode('utf-8').decode('unicode_escape').encode('latin-1').decode('utf-8') if '\\' in s else s,
                         'context': ctx[-70:]})
    uniq = len({r['text'] for r in rows})
    by_surface = {}
    for r in rows:
        by_surface.setdefault(r['surface'], 0)
        by_surface[r['surface']] += 1
    res = {'note': 'All Chinese TEXT() literals in the Unreal runtime (read only). Formatted strings keep their printf fields. Test-only files (*Audit*, *Commandlet*) are excluded from the list.',
           'literals': len(rows), 'unique': uniq, 'testOnlyExcluded': test_rows, 'bySurface': dict(sorted(by_surface.items())),
           'batch1': sum(1 for r in rows if r['batch'] == 'b1'), 'rows': rows}
    json.dump(res, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(out_csv, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['file', 'line', 'function', 'surface', 'batch', 'text'])
        for r in rows:
            w.writerow([r['file'], r['line'], r['function'], r['surface'], r['batch'], r['text']])
    print('literals', len(rows), 'unique', uniq, 'test-only excluded', test_rows, 'batch1', res['batch1'])
    for k, v in res['bySurface'].items():
        print('  %-22s %d' % (k, v))


if __name__ == '__main__':
    main(*sys.argv[1:4])
