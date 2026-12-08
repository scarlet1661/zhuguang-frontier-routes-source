"""Compare full-wrap Shipping frames with the previous isolated mount."""
from pathlib import Path
import sys

from PIL import Image

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01ShingleWrap995.client import base, last, out, pipeline
from K01ShoulderKeeper991 import review as sheet
from Workflow.shared_markdown import insert_before


def main():
    game = pipeline.game
    mount = Path(game.read(out / 'selected-assets.json')['directory'])
    assert game.read(mount / 'create.json') == game.read(mount / 'reopen.json')
    sources = [last.out / 'shipping' / base.name, out / 'shipping' / mount.name]
    for sub in ('', '720'):
        before, after = [game.read(folder / sub / 'capture_summary.json') for folder in sources]
        for key in ('binarySha256', 'seedSha256', 'localEye', 'localAim', 'height', 'fov'):
            assert before[key] == after[key], key
        for key in ('camera', 'rotation', 'exposure', 'fov', 'extension', 'vpHeight', 'vpWidth'):
            assert before['samples'][0][key] == after['samples'][0][key], key
        assert after['mountFilesSha256'] == game.digest(mount / 'mounted/files.json')
        phase = game.read(sources[1] / sub / 'phase-110.json')
        assert phase['actualPackagedClient'] and phase['passed'] and not phase['personalSaveAccessed']
    sheet.dest = dest = out / 'review'
    images = [Image.open(folder / 'ground.png').convert('RGB') for folder in sources]
    labels = ['改前 · MAIN994', '改后 · MAIN995 整圈护瓦']
    assert all(im.size == (1920, 1080) for im in images)
    region = (517, 525, 814, 748)
    for box, width, name in [(region, 440, 'pump.jpg'), ((378, 394, 1306, 773), 610, 'surround.jpg')]:
        sheet.strip([(im.crop(box), title) for im, title in zip(images, labels)], width, name)
    sheet.strip(list(zip(images, labels)), 730, 'boarding.jpg')
    sheet.strip([(Image.open(dest / 'grey-mounted.png'), '装配灰模'),
                 (Image.open(dest / 'grey-edge.png'), '拆去泵盖观察护瓦内沿')], 490, 'grey.jpg')
    game.write(dest / 'comparison.json', dict(
        sources=[str(folder / 'ground.png') for folder in sources], crop=region,
        hashes=[game.digest(folder / 'ground.png') for folder in sources], installedOnDesktop=False))
    if '--record' in sys.argv:
        assert Path(game.read(out / 'playable.json')['launcher']).is_file()
        title = '## MAIN995 · 红隼泵盖四周护瓦延伸（隔离）'
        note = (title + '\n\n从 MAIN994 的右侧延伸接着做，将五块护瓦内沿沿泵盖和两只扣脚连续排布。'
                '原密封圈、泵盖和拨片沿用。局部 720 个方位中 711 个落在瓦面，9 个落在分板缝，'
                '与原泵盖和扣件交线 0。普通 Shipping 登船侧 720p、1080p 同机位实拍与多角度灰模在 '
                'Starship-Unreal-Lab/Automation/Evidence/K01ShingleWrap995/review。隔离挂载 ' + mount.name + '。')
        insert_before(here.parents[2] / 'Starship-Interior/docs/并行开发.md', '## MAIN994 ·', note, identity=title)


if __name__ == '__main__':
    main()
