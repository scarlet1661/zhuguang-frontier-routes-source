"""Read existing exterior receipts and PNGs; no Unreal launch, rendering or asset writes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / 'Automation/Evidence'
OUT = EVIDENCE / 'Exterior418'
ART = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def mip_bytes(width, height, block_bytes):
    """Full 4x4-block mip chain, including minimum one block in the tail."""
    if width < 1 or height < 1 or block_bytes not in (8, 16):
        raise ValueError('Invalid block-compressed texture dimensions/format')
    total = 0
    while True:
        total += ((width + 3) // 4) * ((height + 3) // 4) * block_bytes
        if width == height == 1:
            return total
        width, height = max(1, width // 2), max(1, height // 2)


def summarize(rows):
    # Identity is the runtime asset path, not file/pixel equality. Two separately
    # imported equal PNGs can still allocate two textures; never undercount them.
    unique = {}
    for row in rows:
        asset = row['asset']
        if asset in unique and unique[asset] != row:
            raise ValueError('Conflicting declarations for ' + asset)
        unique[asset] = row
    return dict(uniqueTextures=len(unique), textureReferences=len(rows),
                fullMipBC1Bytes=sum(mip_bytes(*r['size'], 8) for r in unique.values()),
                fullMipBC3orBC7Bytes=sum(mip_bytes(*r['size'], 16) for r in unique.values()))


def require_identity(path, expected):
    if sha(path) != expected:
        raise ValueError('Changed input: ' + str(path))


def audit():
    from PIL import Image
    consumed = {}

    def load(path):
        consumed[str(path)] = sha(path)
        return read(path)

    digests = {
        'port': '9a10afbdb45fad0768d7f14cea0eb476e12548abc086c12694710f616442be0f',
        'shoulder': 'e70dc447605a4d92bb4f5d349ccd8aa0fdb2129636d0ca74384dc1d2f9919da0',
        'fore': 'b83302432d861b4c3b978693ab3bdb0cbab652af3373d1aea17e0a7b200a28b9',
    }
    receipts = {role: load(EVIDENCE / f'Exterior{version}/native' / digests[role] / 'reload.json')
                for role, version in [('port', 411), ('shoulder', 415), ('fore', 417)]}
    for role, receipt in receipts.items():
        if not receipt['passed'] or receipt['candidateManifestSha256'] != digests[role]:
            raise ValueError('Missing accepted native identity: ' + role)
    installations = {role: load(EVIDENCE / name) for role, name in [
        ('port', 'Exterior411/asset-install.json'),
        ('shoulder', 'Exterior416/asset-install.json'),
        ('fore', f'Exterior417/native/{digests["fore"]}/native-assets.json')]}
    roots = {'port': LAB, 'shoulder': LAB, 'fore': LAB / 'Automation/Work/Exterior417Assets'}
    # These are the actual installed/additive assets, not old author status flags.
    native_sizes = {}
    for role, receipt in installations.items():
        for relative, digest in receipt['files'].items():
            p = roots[role] / relative
            require_identity(p, digest)
            consumed[str(p)] = digest
            native_sizes[str(p)] = p.stat().st_size

    groups = [
        ('port', 'candidate-port-section-p0', ['T_K01Port_BC', 'T_K01Port_ORM'],
         ['/Game/Exterior408/Textures/T_BaseColor', '/Game/Exterior408/Textures/T_ORM'],
         '/Game/Exterior408/Materials/MI_K01Port'),
        ('shoulder', 'candidate-starboard-section-p0', ['T_K01Starboard_BC', 'T_K01Starboard_ORM'],
         ['/Game/Exterior412/Textures/T_K01Starboard_BC', '/Game/Exterior412/Textures/T_K01Starboard_ORM'],
         '/Game/Exterior412/Materials/MI_K01StarboardShoulder'),
        ('fore', 'candidate-starboard-hull-p0', ['T_K01StarboardHullFore_BC', 'T_K01StarboardHullFore_ORM'],
         ['/Game/Exterior417/Textures/T_K01StarboardHullFore_BC', '/Game/Exterior417/Textures/T_K01StarboardHullFore_ORM'],
         '/Game/Exterior417/Materials/MI_K01StarboardHullFore'),
    ]
    textures, material_textures = [], {}
    for role, package, names, assets, material in groups:
        manifest = ART / package / 'SHA256SUMS.txt'
        consumed[str(manifest)] = sha(manifest)
        sums = {line[64:].strip().removeprefix('*'): line[:64].lower()
                for line in manifest.read_text('utf-8-sig').splitlines() if line.strip()}
        material_textures[material] = []
        for channel, name, asset in zip(['bc', 'orm'], names, assets):
            p = ART / package / 'textures' / (name + '.png')
            digest = sums[p.relative_to(ART / package).as_posix()]
            require_identity(p, digest)
            consumed[str(p)] = digest
            with Image.open(p) as image:
                size = list(image.size)
                mode = image.mode
            native = receipts[role]['textures'][channel]
            if size != native['size'] or native['sRGB'] != (channel == 'bc'):
                raise ValueError('PNG/native settings differ: ' + str(p))
            row = dict(asset=asset, role=role, size=size, source=str(p), sourceSha256=digest,
                       pngBytes=p.stat().st_size, mode=mode, sRGB=native['sRGB'],
                       compressionSetting=native['compression'], installed=role != 'fore')
            textures.append(row)
            material_textures[material].append(row)

    meshes = dict(receipts['port']['meshes'], **receipts['shoulder']['meshes'])
    proposed = dict(meshes, **receipts['fore']['meshes'])

    def scenario(parts):
        refs = [t for m in parts.values() for material in m['materials']
                for t in material_textures.get(material, [])]
        return dict(**summarize(refs), meshParts=len(parts),
                    triangles=sum(m['triangles'] for m in parts.values()),
                    slotSections=sum(len(m['slots']) for m in parts.values()),
                    bindings={pid: m['materials'] for pid, m in parts.items()})

    installed, candidate = scenario(meshes), scenario(proposed)
    # Also preserve the ready integration patch: this tool must not invalidate it.
    patch = load(EVIDENCE / 'Exterior417/integration-staged/patch.json')
    for row in patch['files']:
        require_identity(LAB / row['path'], row['beforeSha256'])
        consumed[str(LAB / row['path'])] = row['beforeSha256']
    result = dict(task='MAIN418', scope='Five exterior replacement parts; only their new private textures.',
        installedMAIN416=installed, pendingMAIN417=candidate, textures=textures,
        mipModel='Full mip chain: BC1 8 bytes/block; BC3/BC7 16 bytes/block. Neither GPU residency nor cooked-format measurement.',
        excluded=['Original shared industrial textures', 'Render targets, shaders, geometry buffers',
                  'Streaming residency, allocation alignment, other ship/level resources'],
        incrementalPairCosts={str(n): summarize([dict(asset=f'/budget/{channel}', size=[n, n])
                                                 for channel in ('BC', 'ORM')]) for n in (1024, 2048)},
        assetSourceDiskBytesByRole={role: sum(size for p, size in native_sizes.items()
            if Path(p).is_relative_to(roots[role] / ('Content/Exterior' + {'port':'408','shoulder':'412','fore':'417'}[role])))
            for role in roots},
        consumed=consumed, gpuStarted=False, engineStarted=False, personalSaveAccessed=False,
        productionModified=False, preparedMAIN417PatchStillApplicable=True)
    # Read-only consistency across the short audit, not a rerun of asset acceptance.
    for name, digest in consumed.items():
        require_identity(Path(name), digest)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'material-budget.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
    print(json.dumps({k: result[k] for k in ['installedMAIN416', 'pendingMAIN417', 'incrementalPairCosts']}, ensure_ascii=False))


class BudgetTests(unittest.TestCase):
    def test_small_mips_round_to_blocks(self):
        self.assertEqual(mip_bytes(1, 1, 8), 8)
        self.assertEqual(mip_bytes(5, 3, 8), 32)  # 2 + 1 + 1 blocks
        self.assertEqual(mip_bytes(4, 4, 16), 48)

    def test_shared_asset_counted_once_but_equal_distinct_assets_twice(self):
        a = dict(asset='/Game/shared', size=[1024, 1024], sourceSha256='same')
        b = dict(a, asset='/Game/copied')
        self.assertEqual(summarize([a, a])['uniqueTextures'], 1)
        self.assertEqual(summarize([a, b])['fullMipBC1Bytes'], 2 * mip_bytes(1024, 1024, 8))

    def test_conflicting_dimensions_refused(self):
        with self.assertRaises(ValueError):
            summarize([dict(asset='/Game/a', size=[1024, 1024]), dict(asset='/Game/a', size=[2048, 2048])])

    def test_modified_source_refused(self):
        with self.assertRaises(ValueError):
            require_identity(Path(__file__), '0' * 64)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['audit', 'test'])
    args = parser.parse_args()
    if args.action == 'audit':
        audit()
    else:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BudgetTests))
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'tool-check.json').write_text(json.dumps(dict(passed=result.wasSuccessful(), tests=result.testsRun,
            toolSha256=sha(Path(__file__)), gpuStarted=False, engineStarted=False, temporaryFiles=0), indent=2), 'utf-8')
        sys.exit(0 if result.wasSuccessful() else 1)
