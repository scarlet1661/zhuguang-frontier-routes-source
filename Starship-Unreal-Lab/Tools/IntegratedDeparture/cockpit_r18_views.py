"""Compare the fitted cockpit in the ordinary R17 and R18 game, using one player camera path."""
import argparse
from pathlib import Path

from cockpit_joint_views import FRONT
from cockpit_views import camera


ART = camera.helm.OUT
OUT = ART / 'craft-r18'
ANGLES = {
    'pilot-workspace-clean': None, 'over-shoulder-clean': None,
    'port-hand-clean': ([733, -9, 163], [744, -93, 110], 70),
    'starboard-hand-clean': ([733, 9, 163], [752, 101, 110], 70),
    'port-screen-pillar': FRONT['port-screen-pillar'],
    'starboard-screen-pillar': FRONT['starboard-screen-pillar'],
    'seat-back-clean': ([777, -8, 179], [579, 7, 165], 84),
    'heels-clean': None,
}
UPPER = {
    'look-roof': ([611,-32,174], [611.002,-32,374], 123),
    'look-aft': ([611,-32,174], [411,-32,174], 123),
}
HATCH = {'roof-hatch-clean': ([467,8,161], [531,0,245], 83)}
CAPTIONS = {
    'pilot-workspace-clean': '驾驶座', 'over-shoulder-clean': '椅后全舱',
    'port-hand-clean': '左手操纵台', 'starboard-hand-clean': '右手操纵台',
    'port-screen-pillar': '左侧屏与窗柱', 'starboard-screen-pillar': '右侧屏与窗柱',
    'seat-back-clean': '座椅', 'heels-clean': '脚舱',
    'look-roof': '顶棚检修盖', 'look-aft': '入口回望',
    'roof-hatch-clean': '入口仰视 · 整块检修盖',
}


def capture(revision, height, group=''):
    stage = camera.load(camera.RELEASE / ('normal-' + revision) / 'static.json')
    if revision == 'r17':
        prior = camera.load(camera.RELEASE / 'normal-r17/installed.json')
        if not prior['installed'] or prior['hashes'] != stage['hashes']:
            raise ValueError('R17 public and isolated copies differ')
    camera.JOINTS.update({name: view for name, view in {**ANGLES, **UPPER, **HATCH}.items() if view})
    if group and (height != 1080 or revision != 'r17'):
        raise ValueError('Only the previously photographed R17 baseline needs the separate upper group')
    names = list({'upper':UPPER, 'hatch-full':HATCH, '':ANGLES}[group]) if height == 1080 else ['pilot-workspace-clean']
    if revision == 'r18' and height == 1080:
        names.extend(UPPER)
        names.extend(HATCH)
    return camera.photograph(stage, ART / ('native-' + revision), 'haven', height,
                             names, OUT / (revision + ('-'+group if group else '')))


def compare():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 24)
    records = {}
    for revision in ('r17', 'r17-upper', 'r17-hatch-full', 'r18'):
        folder = OUT / revision / 'haven/1080'
        receipts = camera.load(folder / 'player-camera.json')
        raw = camera.load(folder / 'phase-108.json')
        if receipts['rawSHA256'] != camera.digest(folder / 'phase-108.json'):
            raise ValueError('Changed ordinary player camera record')
        records[revision] = (folder, receipts, {r['view']: r for r in raw['presentationMetrics']['samples']})
    output = OUT / 'review'; output.mkdir(parents=True, exist_ok=True)
    keys = ('eye', 'rotation', 'fov', 'seated', 'dock', 'cruise')
    for name in (*ANGLES, *UPPER, *HATCH):
        original = 'r17-hatch-full' if name in HATCH else ('r17-upper' if name in UPPER else 'r17')
        photos = (records[original], records['r18'])
        if (photos[0][1]['geometry'] == photos[1][1]['geometry'] or
                photos[0][1]['clientSHA256'] != photos[1][1]['clientSHA256']):
            raise ValueError('Expected identical production programs and different cockpit assemblies')
        if any(photos[0][2][name][k] != photos[1][2][name][k] for k in keys):
            raise ValueError('Player camera did not match for ' + name)
        board = Image.new('RGB', (1928, 580), (24, 29, 33))
        for side, (folder, record, _) in enumerate(photos):
            path = folder / (name + '.png')
            if camera.digest(path) != record['screenshots'][path.name]:
                raise ValueError('Changed player photo ' + str(path))
            x = side * 968
            ImageDraw.Draw(board).text((x + 12, 2), ('R17 改前' if not side else 'R18 改后')
                                       + ' · ' + CAPTIONS[name], font=font, fill='white')
            with Image.open(path) as pic:
                board.paste(pic.resize((960, 540), Image.Resampling.LANCZOS), (x, 39))
        board.save(output / (name + '-pair.jpg'), quality=96, subsampling=0)
    return output


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('r17', 'r18', 'compare'))
    p.add_argument('--height', type=int, choices=(720, 1080), default=1080)
    p.add_argument('--group', choices=('upper','hatch-full'), default='')
    args = p.parse_args()
    compare() if args.action == 'compare' else capture(args.action, args.height, args.group)
