"""MAIN394: risk-based acceptance; publication alone does not request full regression."""
import argparse
import json
from pathlib import Path
try:
    from .builds import LAB, OUT, digest, load, safe, write
except ImportError:
    from builds import LAB, OUT, digest, load, safe, write

POLICY = 'MAIN394-v1'
BERTH_SELECTION_808 = 'Automation/Evidence/K01Berth808/selection.json'
GALLEY_SELECTION_809 = 'Automation/Evidence/K01Galley809/selection.json'
DINING_SELECTION_820 = 'Automation/Evidence/K01GalleyDining820/selection.json'
BACKLOG_SELECTION_821 = 'Automation/Evidence/K01Backlog821/selection.json'
TABLET_SELECTION_822 = 'Automation/Evidence/K01DutyTablet822/stage.json'
BREAKFAST_SELECTION_826 = 'Automation/Evidence/K01Breakfast826/photography/matched.json'
EXTERIOR_SELECTION_1000 = 'Automation/Evidence/K01Release1000/production-selection.json'
HELM_SELECTION_1008 = 'Automation/Evidence/K01HelmDesktop/production/production-selection.json'
PUMP_738={
    'Content/Wayfarer/PumpCore737/SM_K01_C02_Cartridge.uasset':'165396657e297d476c6ab7f0dbf3d7f5893d7e0d3a5bc9de4582875628bcbd7a',
    'Content/Wayfarer/PumpCore737/SM_K01_C02_Saddle.uasset':'c708ce1d9d00ceacf1c5d33820b1019705bb828942b79adbe672733bac4b1dcb'}
PUMP_BUNDLE_738='e2d52afe433689314f2fe015ffa4d9d1d6fc55ea8f127e8301d9edc988d520ee'
PUMP_739={
    'Content/Wayfarer/Inspection592/Pump/Meshes/part_01693.uasset':'da6e97190a25d2326b23fcd57aa4d96c6f8298c01e9d1d3b9560a629a56cb723',
    'Content/Wayfarer/Inspection592/Pump/Meshes/part_01700.uasset':'c79fbd4e1c0409047e42ca8a325f91f88b54e7ebd678aff803a4fe174b86b9bb',
    'Content/Wayfarer/Inspection739/HandwheelB/SM_K01_C02_HandwheelB.uasset':'8508c3e6e06cac5d7bc09991ebff0d9eef3d198fef289522985b00c885d8caf4',
    'Content/Wayfarer/Inspection739/HandwheelB/SM_K01_C02_ValveGlandB.uasset':'8d5a54214a79070c597206cfdc4fcd016a929c264275275c6f5b75d2a195d150',
    'Content/Wayfarer/Meshes/batch_008_part_01570.uasset':'72a605de098a301518dace49237268ef4f45792e115130537c61577a733f1b50',
    'Content/Wayfarer/Meshes/batch_008_part_01571.uasset':'8199ba62b4a99f0a0b274f11e20de4c3f7744a33ce33259092558e7d984e2cec',
    'Content/Wayfarer/Meshes/batch_002_part_00269.uasset':'cf5722bcc7e6d32672206b863e21da4958bd860ecd3d8e562e85b6b9e204237f'}
PUMP_BUNDLE_739='bc60229bbe42cc82d3f85104081b9e73ce4496e82bde156d4d4ea68e25f49c95'
RACK_BUNDLE_740='bdc0c33367419b2cd270f5bd73c694ab23d62ac85d3055ab5b569668f8d1d7ec'
PUMP_BUNDLE_741='443ae478541f552b58fe9d3e4751994ebb61c9b4d23bc44e25a6ea4c6ecdc3ee'
PUMP_741={
    'Content/Wayfarer/Inspection592/Pump/Meshes/part_01700.uasset':'3d763e956cb158825a907e334f08406aa77b02160ae4c91b7b206fff21a82a30',
    'Content/Wayfarer/Inspection741/Pump/MI_C02_PipeLips_B.uasset':'3562beb404014865b7995b99f68cc33bd23f9cd55cb63c6c216589d2b5827325',
    'Content/Wayfarer/Inspection741/Pump/T_C02_PipeLips_ORM.uasset':'74f785134e35b64cd19e466a98163ceae2ef2db2d16705045dd34d353ac58757'}
PUMP_HEADER_741='a5043d7758157ff7316051c7509cc71b29e847b51b867c365e3c36af2d5ca686'
PUMP_742 = {
    f'Content/Wayfarer/Meshes/batch_009_part_{part}.uasset': sha for part, sha in {
        '01702': 'f3043b7c7c7c039f69153f9500aa7c8edbfe033cbc28f924b07db11dbbd5ca7e',
        '01704': '7d10cb9ccee24c72ce2f38cd59e41b22089a8635b1939a36afd5d859c4012ef5',
        '01705': '4763f5208970d1cc939dc7663389eaacbd4e82e7c6a18342a37a1b5d752e9bf3',
        '01706': '238b6616bd93071d14db163580039a852287084b921031767bbc1c3530c4ae3f',
        '01707': 'ffa3c6b33b9bea87c093797da6ec8189342de4e5b1686a32737d9c3aae238697',
        '01708': 'bce22385d041e22c07d67497a46a0898364f3f4867daee708c758ac62456255e',
        '01709': 'cf4d67c180c022b623b29861c424c025f07d02451533e2f2ed06e6f740030f96',
        '01711': 'b5566edb396772a375610c3cc47c3115ab71fe688e8d4363e8d5016a46611881',
        '01713': 'e3696a2d7deb5bed5e09493bf5f3062413fad435b81ffbf3e647d2ea682b24ab',
        '01714': 'a7cc256202a874eb873b1cc932de6d0a7dcb22fb18b3a707311d27e707a344b9',
        '01715': '997d37bedf3136cb5e282f192b9184c399bffed809d94b05bfdd3564a4bdf97e',
        '01716': '45f0f5774f27a8203bcef3ab757b73b73421479e167b3fb7eac9f323faa85ded',
        '01717': 'ae436101ecd05fcd577e4aba947a8d8e02fe6e74263fe43cf65ee07f8d2167bd',
        '01718': '922b05b546491aa849a4feb59aab0a752c52809b5a389ca6e6dbe8dfbd94b6c8',
    }.items()
}

EXTERIOR_748 = {
    **{'Content/Wayfarer/Meshes/batch_013_part_'+part+'.uasset': sha for part, sha in {
        '02467':'e97db383b4c2c2d113535936b1247d9630aadd33528dc8dc90ef35b1e0ec2baa',
        '02468':'eee0371a9d1b3b4243ea88a2e471d6c3bac6b04cf4a461d196fb8215371559ec',
        '02469':'f236d4b53c7f68c3176b089a4181e1c035f39b5fa8e5ebf1fb1992437012acea',
        '02470':'e647051e5d94ca4c4ae4c6662cb7e30af23c0c7cfbead59a306c761e5a43600d',
        '02471':'af4858fede14b49b6a8d59c686de02b352caa42f8e0f1994d6cc5cd9972028d5',
        '02472':'c86f5b715c633224f213b12446077fff01d1436abca29e985d2378add6f32db4',
        '02492':'80c00569cfd8e1591d5dcab0616a892721499476df56b575f904014c4fb2eb3b',
        '02494':'04d7934d7283c76b0e8523aa520da0e99d812f60fef724050f8ae6e1e2f6ebd0',
    }.items()},
    'Content/Wayfarer/Meshes/batch_010_part_01901.uasset':'1810e75d3aac8846b1592baa184f1a346ebd23f04b0565e9bbc155f7c1bbcc63',
    'Content/Exterior412/Meshes/batch_013_part_02488.uasset':'6513cd2d2cdb7be0ccd00223447b89240d2d5c2a966f2903f7b04a698bd6ee91',
    'Content/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_CargoDoor_Fore.uasset':'e6b045c67eda30f4e0123242a833b392451ffa0a492066e40cb2c88b0469ecb7',
}

COWL_752 = {
    'Content/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_Hull.uasset': 'e57f05147965edd3c81a5f5710e9a28f7988bfc01c936965e82c526b535425fd',
    'Content/Wayfarer/NoseCowl752/MI_C03_CowlSatin.uasset': '099626a162ddc30730d2c8d57fc4382badf07faf8f9bfcee83cab3e5cb132100',
}

CURTAIN_755 = {
    'Content/Wayfarer/Meshes/batch_001_part_00160.uasset': 'a07a95f8381e3ad8287be9c98f8ccbc2e98445b1bf33712317145fe22d744703',
    'Content/Wayfarer/Meshes/batch_001_part_00161.uasset': '1ef124967e8d7f85eb2733b7ccdaa4416e75a1d4ee577e1c1bc4306fd2e4926c',
    'Content/Wayfarer/BunkCurtain755/M_K01_BerthCanvas.uasset': '483b156d45ea7c06387ae76ac09839de2d9c5d2bf5e797667633e24d7f5e983f',
    'Content/Wayfarer/BunkCurtain755/T_K01_BerthCanvas_BC.uasset': '496ca6c673f7832e177eda5dab7592db749856e3015c7b11315586a2b25b258f',
    'Content/Wayfarer/BunkCurtain755/T_K01_BerthCanvas_N.uasset': '7531ca80cdea175c9ae0831a5f7decd41b87cf8b73d5bb515514e4d8bc3b893a',
}

PILOT_SEAT_758 = {
    'Content/Wayfarer/Meshes/batch_000_part_00064.uasset': '4e28d0b190a037dba5efa73d0c01ce17453b22b944411ca2c59247aaf8e09908',
    'Content/Wayfarer/Meshes/batch_000_part_00069.uasset': '79948a4e2f86205171af21fd621d22709befa3dd3378ee08edf53ed5bd53d930',
    'Content/Wayfarer/PilotSeat756/M_K01_SeatWeave.uasset': '364ef5b1131a1013e5a6b7b17c36d50f4b1d90c3f7f24d93102aa102df24383f',
    'Content/Wayfarer/PilotSeat756/T_K01_SeatWeave_BC.uasset': 'c02d9915ff089cb8fdf1f7b4091bb9d8648968d844916550192dfd6a45115479',
    'Content/Wayfarer/PilotSeat756/T_K01_SeatWeave_N.uasset': 'cc3981a048e10da59f1da94f680b42916440a255227bf3f42d8e5254f53e7d6f',
}

CABIN_LOCKERS_760 = {
    "Content/Wayfarer/Meshes/batch_001_part_00149.uasset": "547acc710412e05d4df870b243f0a1519d8e7e3d905b6c29a3949b4b17e14da8",
    "Content/Wayfarer/Meshes/batch_001_part_00151.uasset": "d0692a8e0085b812bb525bf475f373d34167c12caaf2d02cc8d14a96f37a3c7a",
    "Content/Wayfarer/Meshes/batch_001_part_00169.uasset": "d49c6f2d5d10dbfc69248ca46694eba7e087a0413bcebaefc37b805bff476404",
    "Content/Wayfarer/Meshes/batch_001_part_00171.uasset": "bf5ae5d22f86415feab46f88f4ea4616de34ccb00cfe6d98144dea53e27511da",
    "Content/Wayfarer/Meshes/batch_001_part_00174.uasset": "7bd0db1d6ac35fb0f9d3ffacd4308f2e532341e081e78419d0574ac5ee4e8f39",
    "Content/Wayfarer/Meshes/batch_001_part_00176.uasset": "7f8447e60d3f8226c58967c313593f87e63a2828e0e5f1e9c171ed565bee0759",
    "Content/Wayfarer/Meshes/batch_001_part_00196.uasset": "02bf5c6f94f45299b79068bf618a648e3f73f6996c71b8401f1ac7eaa4913e31",
    "Content/Wayfarer/Meshes/batch_005_part_01198.uasset": "b1d92f91b5a84c5b1b1fcf7fcf3a9eb2d64aabbdffaed3fb2875ee422ff1d78b",
    "Content/Wayfarer/Meshes/batch_005_part_01199.uasset": "8926eef8f4384bf81247d4586b5cca82b906a8390a8fc8d246074a058ee31bb5",
    "Content/Wayfarer/Meshes/batch_005_part_01213.uasset": "86863b602f3ccee6101dc0d95acec7c81501b4c927c893fcd5cbec1291269d54",
    "Content/Wayfarer/Meshes/batch_005_part_01214.uasset": "2ecb80999deb2dbe4cadc339ab36c00c7295b825f79938aed7f51535737d78bb",
    "Content/Wayfarer/Meshes/batch_006_part_01299.uasset": "dc4dab09cb18b9b41f25bb6e46141eba9487346a224d67ad33654a7f770ebac7",
    "Content/Wayfarer/Meshes/batch_006_part_01300.uasset": "d4e248c44bc11ad25046305593288dab0c190f2ce3ea9f33f3aeede627a8086d",
    "Content/Wayfarer/Meshes/batch_006_part_01334.uasset": "41f1a9f454443a2cdd293b27549622463f8398e4d1078b95e946809737052cf6",
    "Content/Wayfarer/Meshes/batch_006_part_01335.uasset": "511af98c15035ad5f19cdb6e380b8a6446df412e439696459c2760bb4c61b4eb",
    "Content/Wayfarer/Meshes/batch_006_part_01340.uasset": "32be7822197615cd08ad925918ca8911a9a57a2c815b51663752a5a0bf7671d8",
    "Content/Wayfarer/Meshes/batch_006_part_01341.uasset": "32e5439726e356085886ad15996fa60bc9746fc16ca5ea6d29250f67d2d44d6f",
    "Content/Wayfarer/Meshes/batch_007_part_01376.uasset": "28e1cb6cd2a4142765d1534330305d760a9d4086537e076807dc57e891ad57dd",
    "Content/Wayfarer/Meshes/batch_011_part_02266.uasset": "5a03d2f79bbde4ab14d5bb3c3d36300e421a3a5ae0a3ac233d571aecf9b6b4b6",
    "Content/Wayfarer/Meshes/batch_011_part_02268.uasset": "6b6880bf1b916f5447a34e594006dc24123d6984e442f36ec4e8f569e4e31fb9",
    "Content/Wayfarer/Meshes/batch_011_part_02273.uasset": "581a63b59df7e8b385da8c998ee244721cb3f496b2312aec5e28fa705036bd37",
    "Content/Wayfarer/Meshes/batch_011_part_02275.uasset": "4bb373eda385d6e7bd7913b1b137ae50527f3192c875f15202db07951e17823b"
}

BUNK_ART_782 = 'Automation/Evidence/K01BeddingStudy/underbunk-fronts'
BUNK_MANIFESTS_782 = {
    'sliding-e': ('3c6af2ad9621e7e10b098319a38438c45a97ce38edd46c75d5e0f658220a2f8e', '48574d1efc9a39d25a01f5ded64d92880bf0d0c06a280af3f94be0ad7ffe6158'),
    'sliding-e-return': ('95f5845063454c2e261e27b955dff432561ca59b2ca7a46df35f3fcd762e4e1b', '075dd4bd7cd95d63f37b90781f0edd8dd62d8fdb6905d2a6ee2b01c1d38abe70'),
}

BEDDING_ART_786 = 'Automation/Evidence/K01BeddingStudy/turned-back-b'
# The MAIN782 cupboard already incorporates the level-head R2 bed board.
# The earlier wool container supplies the final blanket's material and textures.
BEDDING_MANIFESTS_786 = {
    'mattress-and-deck-r1': ('0c3ebdd4bcd1b0c2f3fc64b6d912e2673646e45e11000f6c1efbd833a6f9d40c', '330234c435cf72e93e754a69bbab3c4773d87aec3f47a052cabaaf3ce7459c16'),
    'pillow-b-finish': ('ae1682acd028a418f48237d8a143577402406602d17ee25b63ade919ac343afa', '685b2366399444dcb3f0e10b663ae7358f032232674bf4362f3a85a3512c0ab1'),
    'blanket-wool-finish': ('a3b189440528bcc2f292278246fdcdea059441ac3d7121016b625eb3f71e068e', 'e1024db09e297671007e78aee491c25694eedc4ec11682931659843011925d9e'),
    'blanket-relaxed': ('797f59b79bc94e07a9063873da3b43ed1d1bdb9d53ea6a16e38837aea7a84839', '7c5931d03fe253e7c15c9442c2030178b83f6c3d26a88b0e4f6b60c588ea4cdb'),
}

def reviewed_bunk_art(root, directory, manifests):
    assets, packages = {}, {}
    for folder,(native_sha,package_sha) in manifests.items():
        source=root/directory/folder
        native,package=source/'native-ready.json',source/'bundle/files.json'
        if digest(native)!=native_sha or digest(package)!=package_sha:
            raise ValueError(f'Bunk inputs differ from the reviewed sample: {source}')
        for n,h in load(native).items():
            assets[n]=(source/'native'/n,h)
        for n,h in load(package).items():
            packages['WayfarerCandidate/Content/Paks/'+n]=(source/'bundle'/n,h)
    return assets,packages

def bunk_art_782(root):
    return reviewed_bunk_art(root, BUNK_ART_782, BUNK_MANIFESTS_782)

def bedding_art_786(root):
    assets, packages = reviewed_bunk_art(root, BEDDING_ART_786, BEDDING_MANIFESTS_786)
    doors, _ = bunk_art_782(root)
    deck = 'Content/Wayfarer/Meshes/batch_001_part_00146.uasset'
    if assets.keys() & doors.keys() != {deck}:
        raise ValueError('Unexpected overlap with the installed cupboard')
    del assets[deck]  # Older _774_P copy is shadowed by the installed _780_P cupboard.
    return assets, packages

def cabin_lockers_bundle_760(root):
    source = root/'Automation/Evidence/K01CabinLockers760/bundle/files.json'
    if digest(source) != '9c337236c161147f772e4d2770de2a40c3dbad9d7b758489c4c8e74863abbeca':
        raise ValueError('Expected the photographed K-01 cabin cabinet bundle')
    return {'WayfarerCandidate/Content/Paks/'+name: value for name,value in load(source).items()}

def pilot_seat_bundle_758(root):
    manifest = root/'Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shoulder-fit/one-package/bundle/files.json'
    prefix = 'zzzzzzzzzzK01PilotSeatB2Final_757_P'
    expected = {prefix + ext: sha for ext, sha in {
        '.pak': '32be2bd70f324b8a7c25adc4b2cb50c68a6bcacd8d13a9cf0d966f8f2c52dffc',
        '.utoc': '3cc69c4f2d766de3544660784890d644649cdcf4e3ae3ed88e6c46f668111623',
        '.ucas': 'ae25b8b67b5465bd8ccc124a6f4416e92fa1f9515813dbe01c03a5c2630a4a5c',
    }.items()}
    if load(manifest) != expected:
        raise ValueError('Expected the single photographed shoulder-fit B2 bundle')
    return {'WayfarerCandidate/Content/Paks/' + name: sha for name, sha in expected.items()}

def curtain_bundle_755(root):
    manifest = root/'Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall/bundle/files.json'
    if digest(manifest) != 'ee835ec4c937e694e468b9acf5ca2b9f3bea68f75548f53ea1caed5879accb24':
        raise ValueError('Expected the approved upper-fall curtain content')
    return {'WayfarerCandidate/Content/Paks/'+name: sha for name,sha in load(manifest).items()}

def cowl_bundle_752(root):
    manifest = root/'Automation/Evidence/NoseCowl752/satin/bundle/files.json'
    if digest(manifest) != '550c3236738dcd9c9608dfc2dd0623d6c68e9c18b31c50913ebcb2ecd23e2a15':
        raise ValueError('Expected the approved satin nose cowl photographed on MAIN748')
    return {'WayfarerCandidate/Content/Paks/'+name: sha for name,sha in load(manifest).items()}

def exterior_bundle_748(root):
    manifest = root/'Automation/Evidence/Exterior748/face-fit/bundle/files.json'
    if digest(manifest) != 'e7ee9409ee17f64fc20210d0146d6f54b5fdb5a207e4d23784a04a73cc948713':
        raise ValueError('Expected the photographed final exterior container')
    return {'WayfarerCandidate/Content/Paks/'+name: sha for name, sha in load(manifest).items()}

def flange_bundle_742(root):
    manifest = root/'Automation/Evidence/PumpFlanges742/relief-radius/combined/files.json'
    if digest(manifest) != 'c29cb81d5e8966a65742aa3ad72c83fd7d4c4fc50eb52ba9952bab446b09b1c5':
        raise ValueError('Expected the two photographed B2 flange containers')
    return {'WayfarerCandidate/Content/Paks/'+name: sha for name, sha in load(manifest).items()}

RACK_740={
    'Automation/Evidence/IndustrialSample740/native/SM_W06I_SampleCassetteRack.uasset':'dd229751d52c7074fde1510c7d6674756f4f53a5ea5797b11b336ad531d01d54',
    'Automation/Evidence/IndustrialSample740/bundle/assembly.json':'a5bb639fd8b1cfcfaa9f6878bc7f59b2e608ed9c518950258a684a7f30a79cc7',
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerStationInterior.cpp':'a9e555fe6f5a844f0d6e58bf42c270b026ae2afd33bc2393be8eaab5cacbb173'}
HEADER_BUNDLE_731='0e2e83a6fccaa330d9b32d530baa0738b10c2563efc6c675d26facaf511c1721'
HEADER_731={'Content/Wayfarer/Meshes/batch_005_part_01067.uasset':'389dd5e02828805aa0c10aae3c29a4c1e918afe8ca1e1997fd84ba01587df5e9'}
FRAMES_730={
    'Content/Wayfarer/Meshes/batch_005_part_01067.uasset':'b2bd41450a9bddfa015aaf96f7e66e68a0ebb1bef5028aa414b44a58fdbb8a8e',
    'Content/Wayfarer/Meshes/batch_011_part_02333.uasset':'ce2b42675d6fe2a553080d4000b7dc9936522d8276cbe845218b621a2647434b',
    'Content/Wayfarer/Meshes/batch_005_part_01041.uasset':'45c2d1ed2bed6202f618b24a771a719f95fd52e5090f3483ae7922ac1ba61c9e',
    'Content/Wayfarer/Meshes/batch_005_part_01117.uasset':'f2d6b154e7e26fce03091d496731a7809be0d55b76277aedd2c79f40602611f1'}
CABINET_LETTERING_726={
    'Content/Wayfarer/Distribution725/SM_K01_Distribution.uasset':'0bee66e5ea5e25acbbc3f91dffde263e88c5d763bc5d22eb158c2df998a624f3',
    **{'Content/Wayfarer/Runtime/FreightArt132/Signs/SIGN_PWR_'+name+'.uasset':sha for name,sha in {
        'L12':'0cc0553260817e99d21b24a868e0eae360ad1e47d16d808933bac3aae013609c',
        'L16':'f44bb02d77decc1881b5d6bb551ada0b242843d8771321ea4cf87a3da8f7d4dc',
        'L8':'b20e6c26644abf02d732a197135e0bdc815faec2a4b4ad7f18e992e268233fe4',
        'R12':'c5cab3df3732482ec6836d494c4a30270bf413dcd749d13348275cba1ad217f1',
        'R16':'5af4343a2aa284965bcb240d6330d76c275b5a51cb99280a4a21c0f300827e05',
        'R8':'dee16fb21602b12b8d2bae9b3719d9b7ed2d4ab6fd391624a9123ee225b32f73'}.items()}}
CIRCUIT_727 = {
    'Content/Wayfarer/Runtime/FreightArt132/Signs/SIGN_PWR_L16.uasset':'3b7dfce838da94bbe0d1377ff72ff5d74af54abbe61b9918a70a2a625e9a6904',
    'Content/Wayfarer/Runtime/FreightArt132/Signs/SIGN_PWR_R16.uasset':'c1f3a6fd2086dd4f933a866129e99174e97e97a59dfa239b14a3fe27362cdcbf'}
SOURCE = Path('Plugins/WayfarerRuntime/Source')
DISPATCH_729 = {
    'WayfarerRuntime/Public/WayfarerRobotGround.h':'009ea6e1a4e88d4b2b5a16ab438a7275c056f9907c516d2e62596bb592895240',
    'WayfarerRuntime/Private/WayfarerRobotGround.cpp':'4880ba0682104dc85b0e4e6903182c5ce418c3445d2ca536201b49252d4105c5',
}
SUITES = ('copy-layout','rules','native-map','render','cross-process-freight','release-binary')
IMPACTS = ('docs','workflow','audit','ui','shared-ui','visual','transaction','navigation','core')

SILL_728={
    **{'Content/Wayfarer/Meshes/batch_010_part_'+str(n).zfill(5)+'.uasset':sha for n,sha in enumerate((
        'd33f575fcdba76b77aadc122b14a09af626e3e0cff2436cf6196b2aa408664d1',
        'be8945d26436ecfa4f52964ab9cc0e2207041834d8db968ba6f8fb9dbfa0c31d',
        'dbe766ba33dbeeb3c26ba55469d9690d2eb531f210f441d9ff14f87ad62c0038',
        '2da654403ad0b5099248e0584cdd6f53cebc69c4f32f4c148a357a63901b3a0d',
        '22acaafd672932e7d8868a6778fe12f466176280828e326468f5e3c35bc2522c',
        '42b333a4c148a867d83126c53a4fb0f2a7fcbd4d1bf253658b6b5aea70f20956'),1963)},
    **{'Content/Wayfarer/TestServiceSillR2/'+n+'.uasset':sha for n,sha in {
        'MI_ServiceSill':'8c0ec0e324167cc3742ca0f6e0db2d40b8774cf9eb601b9328876cc3fb989f4a',
        'T_ServiceSill_BC':'57864d8de22b2fb8db9414ebf6309cfe236c49f4e0045ff735d5e38c9898b43d',
        'T_ServiceSill_N':'815ff83a7947522b0e336cb2611637d42775bbfab5d9e8160abf98c5d1fe0794',
        'T_ServiceSill_ORM':'d8d4d27bc5a9b7862622b2268a7556ea10de98b58d9a4a500e679f29cbd366e0'}.items()}}

DISPATCH_754 = {
    'WayfarerRuntime/Public/WayfarerRobotGround.h':'0e6b743ee5617b6b8be07c7f4a32fbb6759c0ce750eef494d66894ab8c507e6f',
    'WayfarerRuntime/Private/WayfarerRobotGround.cpp':'61d0657e4af27362905b4b6cd5f4760f8cfbd14105a771354e18d001e923c2f3',
}

def classify(name):
    normalized=Path(name).as_posix()
    if normalized in (BERTH_SELECTION_808, GALLEY_SELECTION_809, DINING_SELECTION_820, BACKLOG_SELECTION_821, TABLET_SELECTION_822, BREAKFAST_SELECTION_826, EXTERIOR_SELECTION_1000, HELM_SELECTION_1008):
        return 'visual'
    if normalized.endswith('.uasset'):
        for directory, art in ((BUNK_ART_782, bunk_art_782), (BEDDING_ART_786, bedding_art_786)):
            if normalized.startswith(directory+'/') and any(
                normalized==p.relative_to(LAB).as_posix() and digest(p)==h for p,h in art(LAB)[0].values()
            ):
                return 'visual'
    bunk_input={
        'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'6119d2fb0e9a152bb63061a7bbdaa763e42c95466a0da660d3f41f51e48c5f41',
        'WayfarerRuntime/Private/WayfarerInteraction.cpp':'f06b814cd18f323b27787d4697c9729622616d069d48584a281db65a4a59beef',
    }
    # These exact revisions route E to transient doors. No game state is committed.
    if any(normalized==(SOURCE/n).as_posix() and digest(LAB/name)==h for n,h in bunk_input.items()):
        return 'ui'
    if any(normalized in assets and digest(LAB/name)==assets[normalized] for assets in (CABINET_LETTERING_726,CIRCUIT_727,SILL_728,FRAMES_730,HEADER_731,PUMP_738,PUMP_739,RACK_740,PUMP_741,PUMP_742,EXTERIOR_748,COWL_752,CURTAIN_755,PILOT_SEAT_758,CABIN_LOCKERS_760)):
        return 'visual'
    if normalized==(SOURCE/'WayfarerRuntime/Private/WayfarerPump592.h').as_posix() and digest(LAB/name)==PUMP_HEADER_741:
        return 'visual'  # Accept the private finish only on the casing of the existing pump.
    path = str(name).replace('\\','/').lower(); base = path.rsplit('/',1)[-1]
    if path=='content/wayfarer/distribution725/sm_k01_distribution.uasset' and digest(LAB/name)=='0af2a5a2b47964a657d9aaa94eef808b11678a7b38e4d37797e78ae58a4817c6':
        return 'visual'  # Native reopen confirms a static cosmetic cabinet with no collision.
    # MAIN724 replaces the mine foundation's visible/query mesh and lights its berth.
    mine724 = {
        'content/world428/data/assembly.json':'f5d7b665f7b80daa94b9e82a86e1b62dcec01abceb2882248a176a4651fec004',
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp':'d130204b3d225ce874b12f6aa791ec83e82280c1cf6e5510029bc62c56a775aa',
    }
    if path in mine724 and digest(LAB/name)==mine724[path]: return 'navigation'
    if any(path==(SOURCE/n).as_posix().lower() and digest(LAB/name)==sha
           for revision in (DISPATCH_729, DISPATCH_754) for n,sha in revision.items()):
        return 'robot-ground'
    # Exact wheel-support implementation: same support decisions and service arrival.
    # Keep the focused native check and both rendered robot-route checks for this revision.
    if (path=='plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerrobotground.cpp'
            and digest(LAB/name)=='a65be9cec7803ba8e43a764d08619a0436144f078066388745c1d3a4b8a2344d'):
        return 'visual'
    cooling721 = {
        'content/vessels/c03/bindings.json': '0e9cd177c089783677882674705795ac86802fcd48ec31a32a14e51a3ef315b0',
        'content/wayfarer/coolingservice/r0f1e4d8040069e4f/meshes/sm_c03_cooling_a.uasset': '45bbd5438aff53197b97bbb9de48ccbd0994c9b37e037e67a17e923c053f9e7d',
    }
    if path in cooling721 and digest(LAB/name) == cooling721[path]: return 'visual'
    desk719 = {
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarersurfaceart.cpp':'2a2bcbb397202797e917d9e5c769e13eec76d1d28d4ffae164daa87d37a7ffe0',
        'content/wayfarer/runtime/surfaceports162/agp005/meshes/sm_agp005_servicedeskshelter.uasset':'a49cd7fe476b791b2ba41d6efe205b56b76474ef2eaebaf42f67216ee23ea271',
        'sourcedata/surfaceports162/import-plan.json':'98c471039c53913456e693a0181d1b3c42bc4cf85f5e6bdda0d1b54dcaa4fea8',
    }
    if path in desk719 and digest(LAB/name)==desk719[path]:return 'visual'
    # Reviewed C03 transform-write cache. It affects boarding, gear and cargo motion.
    mechanism718 = {
        'wayfarervesselbinding.h':'dad772d4a5f82c5a5ed18f8f3d9f49acf22a6ec9ee215ff36b44e8344f582c5c',
        'wayfarervesselbinding.cpp':'73d17538ac948e4004c31bcc7c3870717b6e8d63e35f8ca370d1f3c27c0ccbef',
        'wayfarervesselinterior.h':'82d50355c073cd6e8637c99143f5da47fbb7760c11066224085917b1159c089f',
        'wayfarervesselinterior.cpp':'15183dc938c1bd1847d5417f99366a5d68aea427d91ead8edd4ed32fbea5391b',
    }
    if path.startswith('plugins/wayfarerruntime/source/wayfarerruntime/private/') and base in mechanism718 and digest(LAB/name)==mechanism718[base]:
        return 'navigation'
    tray716 = {
        'content/industrial495/data/assembly.json':'1a29561b42856cfddaf0764902548a5f002a0b8b79d36359123f583eaa99ad6e',
        'content/industrial495/interior/sm_w06i_counterhandoff.uasset':'59c4831e91473bd9d40ef9797550bf542e2d41a4237b3aff3b23c3b9cccacc81',
    }
    if path in tray716 and digest(LAB/name)==tray716[path]:return 'visual'
    frame717 = {
        'content/industrial495/data/assembly.json':'4cd38acae8204392fe086c1985642ede1961eaebeac7f54b0779bd68bf96c57f',
        'content/industrial495/interior/sm_w06i_spinewallsframer1.uasset':'3cd26968418db29fe1f8b9d01cb938ef3b84299cf684d941175038f63f269fb1',
    }
    if path in frame717 and digest(LAB/name)==frame717[path]:return 'visual'
    # MAIN715 changes only 011's display. The query mesh and the native bounds check are retained.
    fold715 = {
        'content/world428/data/assembly.json': '4072fbc2999c640831f3199d87c1f93b73a0454b9bb4970866d65f92643724ef',
        'content/world428/orebin714/meshes/sm_w04_mine_orebin011fold.uasset': 'ad00eb975e9c25c0d84d891a45932d13ee31b584ebe9802a4486816d2d6fe12c',
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': '767553efedb18d9d082d00a640f4cb745202cda8e5a2858cfe358bf688b6d39f',
    }
    if path in fold715 and digest(LAB/name)==fold715[path]:return 'visual'
    cluster714={'content/world428/data/environment571.json':'6dc47e0ee6b0d0e480b955fe89c6de836db65216ac5960a3b39cc22df922e5ea',
                'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerbeltenvironment.cpp':'e2f8baff4eec8f03d1218666c4a25bcfb02bc99f1b8c87a68cdfee43c20da858'}
    if path in cluster714 and digest(LAB/name)==cluster714[path]:return 'navigation'
    notch713={'content/world428/data/environment571.json':'7e31f4cda0731ac7ce55c392b95b7ba9fb7aa19f3ccddd374819262783dbcf5a',
              'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerbeltenvironment.cpp':'d538a98c45671f533dbb36ae2290cba2651616a707e5e566a29b1e20665b18c1'}
    if path in notch713 and digest(LAB/name)==notch713[path]:return 'navigation'
    if path=='plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp' and digest(LAB/name)=='8e8717d5c3569a57ad63f5361ccb3be50e6a8ca577bd8d63a5e9b553f8e6fdba':
        return 'visual'  # MAIN712 adds one mine-only ServiceLamp call.
    # Static yard display only. Queries retain the original component; the
    # isolated observer toggles the display exclusively for the paired frames.
    yard701={
        'content/world428/data/assembly.json':'c02db98ecc0624dc0912e91c8117b53799dd315ab8d0a96a1d2eef3234acb4f9',
        'content/world428/reuse701/sm_w11_beltyard_storageyard_truss701.uasset':'da60f0143cf83d918f46c91a01f6cb60e4a719a34131254df5845f6c7ce839a4',
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp':'9ba3abd7c77abc8d010f023c4df3caddd708efb8e14449aa9fdb34912aad99f0',
    }
    if path in yard701 and digest(LAB/name)==yard701[path]:return 'visual'
    access698={
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworld.cpp':'4aca0fdfbae170808b518021697e7488dd86e51ed55168147d316094125133e3',
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp':'cadf210687bf1bede5647a9c5344ce67150603c2625d1ac38640912527e84ba1',
        'content/world428/data/assembly.json':'5f27f020aa7554688c545ddf214d39472a06166f6d0177e9595a37944799ddf5',
        'content/inspection698/sm_bin011access.uasset':'f83acedaf6d141d42e309cb84e033d56eeab38bab7ae1e51e5eaf51bfe914f71',
        'content/inspection698/sm_havensigngallery.uasset':'ff40ca776e99d16403a51e5cbb727e05d1d736c04b1dfbf5558fea08f79add3a',
    }
    if path in access698 and digest(LAB/name)==access698[path]:return 'visual'
    # Reviewed presentation delta from the MAIN665 desktop. The two optional
    # mine display replacements have no binding in the ordinary assembly.
    lamp692={
        'private/wayfarerbeltenvironment.cpp':'63b96628419bd5ca182daa162e45112041ced0dd8f87958cdc95a931c9cb0190',
        'private/wayfarergameruntime.cpp':'dbfe437f0ebdcef47932d5265fcbde9b5f0b6c9302171bdcf1382cef8a980fc0',
        'private/wayfarerouterart.cpp':'1ddf820b2fc67a9c6ab61443b3a56352649b4e689996855ec5112aba994bb4fd',
        'private/wayfarerworld.cpp':'b15de7adf0641599cd576e38722e60ad87546713a9fc3918636e400f2999bf38',
        'private/wayfarerworldstellar.cpp':'8eeffcafe783ec73678c9d1b3c3ba0ae409c5a6710c8e6aa3ade651c0782af28',
        'public/wayfarerworld.h':'787cb171c88bf30b7b401222c88d3a7f098c04fd6df4e70a0b7747d492a53e73',
        'content/wayfarer/hangar690/meshes/sm_w08_gearservicelamp.uasset':'89badf1e95e1b3bfe22fa235d003f51a300eef4a37fc2c9f988e75294169746f'}
    expected=lamp692.get(path.removeprefix('plugins/wayfarerruntime/source/wayfarerruntime/'))
    if expected and digest(LAB/name)==expected:return 'visual'
    if path.endswith('/private/wayfarerworld.cpp') and digest(LAB/name)=='88e06165fbe1f3a34811a81fb3ee77678e1c50deb773f34246fe9980f3511c1c':
        return 'visual'  # Only the Haven service lamp's emitter moved 6.5 cm.
    # One mesh binding changes; the original mine query mesh remains installed.
    foreground665 = {
        'content/inspection660/sm_minerock_foreground.uasset':'921c567e7357bd0657da69a757c076b8bf5e9073e3aca45a63575564f1ddf732',
        'content/world428/data/assembly.json':'44198c157a72bd363c9c9dd393c58d3ab7f216af15611c88270e5a149eceef4a',
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp':'0bb68c5f4e51fb62cdc813882e37a9f18e95dfff40fd65343fc71da24b7dc310',
    }
    if path in foreground665 and digest(LAB/str(name))==foreground665[path]: return 'visual'
    # Read-only contact measurements used by the tank LOD audit.
    # "Dock" in these verified texture and material names denotes the reflected room.
    glass657 = {
        'content/wayfarer/canopy657/m_havendockglass.uasset':'fc441adbe7a77f20f48fbe12336cfd37344a9a7b4b3370de7e5e176a1eecc44c',
        'content/wayfarer/canopy657/t_havendockenvironment.uasset':'4003188faea9317dd8b6e60e26e072dc817c166519dd077a5bf897e596c2fc84',
    }
    if path in glass657 and digest(LAB/str(name))==glass657[path]: return 'visual'
    if path=='automation/evidence/passage650/tank-lod-contacts.json' and digest(LAB/str(name))=='69409f2834b95dba19f0900995ecd900253741e0032267d1ebeec943771878de':return 'audit'
    # MAIN650 restores the existing render LODs only on the visible north hub tanks.
    if path=='plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp' and digest(LAB/str(name))=='bd2b26a50311adc2572cc17f7afc9548bc0ac3d8bb0e3b5ca8bc4931cf4288af':return 'visual'
    # MAIN649 adds one collision-free support mesh at the north hub only.
    tank649 = {
        'content/world428/tanks647/sm_hubtanksupports.uasset': '94ef0638549317aea46fc9b414e45706393d422d5ed56d895de81da3d43d8d7c',
        'content/world428/data/assembly.json': 'be2268c3ca02ad7458ba9e15867bfb219b9160dd8d10bd914dbf64eaac560701',
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': '97b11c22203a907ee0f5b1a152769db70fae3904a6785ad30cc1f794bb143b87',
    }
    if path in tank649 and digest(LAB/str(name))==tank649[path]: return 'visual'
    # MAIN624 changes the belt mine's visible rim and a non-colliding wall.
    # The query rock, transform, flight lanes and work lights remain as in 619.
    mouth624 = {
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp':'f9911537701b8e6876e6470b0c3e59b4abf846135323f5e921d0a6604e0a1a7f',
        'automation/evidence/mouth624/assembly-candidate.json':'5c60b440a09127124f1b27cf5fb3863acd9fc3eacdd1304f061cb25697aabc6e',
        'automation/work/release382assets/content/world428/rim619/sm_w14_motherrock_rim619.uasset':'5d519655d3bdaff64c9bbf1b4401ed789f1c48e518a10acf498c2c216e295bcb',
        'automation/work/release382assets/content/world428/northwall624/sm_northmouthgallery.uasset':'d74c2fa2334fb4d90ef9537b3ffd22fdd8115dd3a964c4b3c3349bc8862db75d',
    }
    if path in mouth624 and digest(LAB/str(name))==mouth624[path]:return 'visual'
    gantry619 = {
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp':'ef10df559369e6f62c916fb1c01ab2956574a2e1713472beac99e4a767c2d68d',
        'automation/evidence/gantry618/review/assembly-candidate.json':'f75d23f45f0ba2a4f5a5912eb57718d7eed2f2c89ad4fe71bda755678698a69a',
        'automation/work/release382assets/content/world428/gantry619/meshes/sm_w04_mine_loadergantry.uasset':'73ee44148cb43bf469c4b7850bec2bc6beb8a50f76813459ed7c8cfb10135dbf',
    }
    if path in gantry619 and digest(LAB/str(name))==gantry619[path]:return 'visual'
    if path=='automation/evidence/cutface616/service-lod/bundle/assembly.json' and digest(LAB/str(name))=='b996b21c372ee2ad52506aff9da0a880cea67686acce034c48d01fbb11ba4724':
        return 'visual'  # Only the mine service module's forced render LOD changes.
    # The mounted cavern changes world collision and site lighting; the voyage must exercise manual handoff.
    cavern615 = {
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp':'0bae1863d4390f813775f2e16c8559bbd1fa16e974346428bc58aff79531f5f4',
        'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h':'f547627849b03cb467f15dd012d2d99191c80022a27768cdd9693b48087b71d6',
        'automation/evidence/cavern615/assembly-candidate.json':'aa192bd2343335ea8861c133b11ad1c0c28f2b13a21210e02dfe6711d50cb9d3',
    }
    if path in cavern615 and digest(LAB/str(name))==cavern615[path]:return 'navigation'
    # MAIN611: three bin skins; original query geometry, pose and assembly retained.
    ore_bin = {
        'automation/work/release382assets/content/world428/orebin611/meshes/sm_w04_mine_orebin.uasset': '750114dc499cfda8dfe18b4c3f8feec339a3fc3dc5e86c2e05c668cb0e19bcc8',
        'automation/evidence/orebin611/assembly-candidate.json': '840da59c20cf0126416bc434a8497769fddc4e49839430ca7c7a4938f61142e6',
        'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': '8ddbd97ab18daa9717891cc0da318c91a8cc084be862dab9656a6fe4bffcbff9',
    }
    if path in ore_bin and digest(LAB / str(name)) == ore_bin[path]: return 'visual'
    # MAIN608: four native-reopened, collision-free cockpit liner meshes.
    liner608 = {
        'automation/work/release382assets/content/wayfarer/inspection608/liner/part_00122.uasset': 'ad7656a03a93aa225a8bd28fb2d222931c84a3a91fc9e16cb70c58f05eb5c80e',
        'automation/work/release382assets/content/wayfarer/inspection608/liner/part_00127.uasset': '02b4f64d85ed1c1532dc14395849c4c70a5e9b38105372d5efad62198432c117',
        'automation/work/release382assets/content/wayfarer/inspection608/liner/part_02241.uasset': 'cf6c9d3d866480d69e38930c5e7f0e9dad9d44b125cee765ee3475343a757dea',
        'automation/work/release382assets/content/wayfarer/inspection608/liner/part_02243.uasset': 'bf13bd052afbd8157bb105455dd70e5074ad86f7f0fb60f44f52c0cc5518fd9b',
    }
    if path in liner608 and digest(LAB / str(name)) == liner608[path]: return 'visual'
    # MAIN589: verified static NoCollision equipment, private geometry and material only.
    workbay589={'automation/work/release382assets/content/wayfarer/inspection589/workbay/materials/mi_d03_workbaya.uasset': 'cf8a9a771118f728d9e56d1c39d816adc6d46b1fa97a15e80a1ebd4e6d52be20', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00227.uasset': 'f2ab5591280f79d2aa19eeb03959da65f5f22324d6d146d6ef133b1f6810df15', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00228.uasset': 'a17288e937c2605779b6b9641f3515903e7d8e724c6d05827a92276af4f65f21', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00229.uasset': '2b174dad32231ab751d37a2995ac1fa8e3329e41d61e565827e16211b79e6c0d', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00230.uasset': '3827538304897380a0cdf77118bf11998f1acb10583c5c14858bf6bc463ae8b9', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00231.uasset': 'dc1edd4619e5cc4fb4c7f3e0b745f78fca22316621aed9cdffadb70291e22edd', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00232.uasset': '96d4b468936910458837fa2e99a16df77c769572462aed5d9b70964f99ca55c7', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00233.uasset': 'dc95639c4d5881c714fd8c5f8e92cb32770e249c216dff45aa6d6ca131f0f513', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00234.uasset': '51019d783e3669503745c4204d0ecc47b663c4fdfc1a568f921b981ed56110b7', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00235.uasset': '6b310eb33475448aa0b4493ce68506118970c4af90aed0200b29b35e93117fe6', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00236.uasset': 'cd3dd9af5c2084ff618d0aad70a555d00be60edcebeeb925943e565eda7ff01e', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_00237.uasset': '2c7ea2bdf65828ff33c18faa96f428c229173ae56068b75b0146f8720dde3a29', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01564.uasset': '1f53ec26d26245da0bce894739522665ea9daf172835c96c707e364f0fa1ff1e', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01565.uasset': '97aa1f23586333491eb52f4a1a46113273420dd32145d401a625d820a3ca642c', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01566.uasset': 'e6cb2a229fcf850639c4e781caaa1eb346d930c78156f261c68c8fe7948081c2', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01567.uasset': 'cd7d4d3e78f2b938be410e1e494b8b5ff2765fcfadc4189dff554bc43cf83189', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01568.uasset': '0e1b5c4b3dda5c8aa08c1e7fe6d5f5f8023fd614c452d83f839e167fdf3b2f22', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01582.uasset': '9ca323daa50a8a88f4a5cac8e38370ebe21fda7e1f21d7c831e1c7f49919cd12', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01583.uasset': '4dae39c63fd63829c282a44a0492b2a9aaea21d099e147b97d8dd86f8fe0586b', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01584.uasset': 'f461ac6ddc59c3e4c0c4cd45618aa5a1c8ed20ca00fc89d8312f1a95cce86f53', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01585.uasset': '4b694e8447d0195aadba4b2d946f4f5d119b14063e5fb0f9a9cd1c48e49aa356', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/meshes/part_01586.uasset': '135b77d046c2da4287863b76d9454e2a5546bf510f92f81083e858ae8b6c72ef', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/textures/t_d03_workbaya_basecolor.uasset': '664276c1e345cabeabe478824c3ace4819ad553dd711ce9dace0a139bbb32f58', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/textures/t_d03_workbaya_normal.uasset': '7c3b60a70c83ce2da3d8c784efe097c3a8367cc515170a5ebc65e278b229316f', 'automation/work/release382assets/content/wayfarer/inspection589/workbay/textures/t_d03_workbaya_orm.uasset': 'd2e9ae277860e3f49121b5dc8242d321cfdcd1173e5fab0fc62d1e5148d9ae82', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': '6c0bf75f39f9358691cb6b5855d2259b32ce476a2a31988bf93abb1196b456ef', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworkbay589.h': '7405977ad46d3f3a814505c0871bbb840d8cbbcc0a53d52cf3d9c102675a71ec'}
    if path in workbay589 and digest(LAB/str(name))==workbay589[path]: return 'visual'
    # MAIN591: verified static NoCollision equipment, private geometry and material only.
    workbay591={'automation/work/release382assets/content/wayfarer/inspection591/workbay/materials/mi_d03_workbaya_p2.uasset': 'eefe936305d3e22dca6f05ac4760dcd68070a28da6ea2c44bba20606c65c31c1', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/materials/m_d03_workbaya_nobakeao.uasset': '1ad3c1bcbb4393a0ef3e591139fe15d918e67d44ff6ebb4c8f6e40e686657945', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00240.uasset': '192dc2171af38e60f6280c4135472f2accdd60b481ba59e3e965368f1b187123', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00241.uasset': '5580fcc92bae278ca9cc845b02697f12e27922e6863cda31ba6844613b9f9cc1', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00242.uasset': '757fed9740906228209d6b7ad7257e93442a89162325a72d423bf731f5d5ea1d', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00243.uasset': '32ae4f957611f87ea0a34cad4ecabe25148577dcdfe949784d5c007dd860d1dc', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00244.uasset': 'a4212c4ff7f4578638cc363bbd034189b0e4bfc2130fe6b0b06b84abdeeae453', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00245.uasset': 'd8c43df557c5c6c19007a521359e56c54e4e8d7a99085275bbad10eee48c113b', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00246.uasset': '425bf019e2831dfc347943366bfa4b83637e464bba496b408617451b03831e8a', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00247.uasset': 'd856130810b2a672c3296ea9ddcb60a091503310da590ddc800fe02c780fd43b', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00248.uasset': '4f9c9d0a158d6458cfbb888cc52521d8529ea317869d846cb34c31faa8e188f6', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00249.uasset': '8d768e465e25aa75aa391f9a550800a2ca3135b05b82b574c59c97f8047f7202', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_00250.uasset': '93f7c7ce225252471ca2b5a84fa19a476c947d053f4d14892e39991f955ef38f', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01608.uasset': 'b933d348f509fcc3f957cccdfe7d004caa43edf3474a483d5dd0c8b08e5fdc95', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01609.uasset': '4ef57394bdf6e9d6150bd49b7e5abf3aa933594efb72404885def9328b103925', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01610.uasset': '8ccd16f408427df499b1f57590c36e5f9dab0a8d6177b378d83b35b161d13cf7', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01611.uasset': '7dbed348864bd20395f96ec2cf2e37130985df131ef7a324aa6ea6d569472115', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01612.uasset': '60b5d6a6841643a6b6abfa90b993da9aad53a04f0803127f5f1a60bfb9ebd85b', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01626.uasset': 'f925b658a326f323da04efa81f0515992fc1ed569660f514880cb6eec87f7c46', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01627.uasset': '30b2c19474ffa7571da7ab42b529d329fed47717db068f5cd87786b83dd73833', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01628.uasset': 'a1205df3a03f042f2a613d583bd0ad2aa9a9b79bf316964d9ac2b2ba34bddee2', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01629.uasset': 'db3088c2ea329217b93902d18376da33bfedc8e21b7d741e2f44ffd70915661b', 'automation/work/release382assets/content/wayfarer/inspection591/workbay/meshes/part_01630.uasset': 'f233265678569bdb6eb3414f29a0d520c2bf386b0eb0db409857cbc58e66af65', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': '9c7448a5742086b53034e523c9200f9590a1b384a33fc3135e5174855399584d', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworkbay591.h': '9b284d497dc6190af5be2d8d9d5d4ce98107138c91b99072a46fa4b5af253dcf'}
    if path in workbay591 and digest(LAB/str(name))==workbay591[path]: return 'visual'
    # MAIN592: verified static NoCollision equipment, private geometry and material only.
    pump592={'automation/work/release382assets/content/wayfarer/inspection592/pump/materials/mi_k0102_pump.uasset': '6fbcefb9cc079cd368419121986c948def0e9e386beba211bbf67d2495f10445', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01693.uasset': '8ec84c09a8fbbe09dd1a704fd681feb423a41b63ea9cc0bb6b305851a2c187a7', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01694.uasset': '66679c0af41fa01a3ece2da22d7faed31bae2a301bcf10c1a541e3aa70282211', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01695.uasset': '29e2779600eee0c8170d7b66ff82c006d3510e6017a963ae67bddc98fb5fa70d', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01696.uasset': '5d2e46670604ad39cf16fe6231ac76b796f2e1909427fbb71612a1e0cbc8047f', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01697.uasset': '20ad3dc163b3cde185fde9dd0b6032e5501c7d634b1ae2edc6a5000de5d6c1dc', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01698.uasset': '3d48608b025573c7fe493da9359d0627437d41dc90b1d529d4bd77c1a23b927e', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01699.uasset': 'ea6765be5010849fbeaeedd835c528e3a83dff4fe82b2c912ff4668c11adb0ee', 'automation/work/release382assets/content/wayfarer/inspection592/pump/meshes/part_01700.uasset': '0942dc1c51d7ef7712aa4b6e63260c61b5866037355ce05b2339b9bac7a96e56', 'automation/work/release382assets/content/wayfarer/inspection592/pump/textures/t_k0102_pump_bc.uasset': 'bdbfe36d3e11059f370a9e0be3f65c27e4a0fbe9ffe4bdd8ca139712760d1d59', 'automation/work/release382assets/content/wayfarer/inspection592/pump/textures/t_k0102_pump_orm.uasset': '45b35b8b192dd76553b66ca46f81718df7c0ec8a84f71f440101ab4a14b822ae', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': 'da3aa6657c11ff3ff7db75e8bc02d6ef4cb0dbedac9fbce70930eb03d303f0eb', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerpump592.h': 'a24b2d52082fbfa49f0af3965119f319ef591f6ac3d68c169a84df4316e5aada'}
    if path in pump592 and digest(LAB/str(name))==pump592[path]: return 'visual'
    # MAIN594: verified static NoCollision equipment, private geometry and material only.
    workbay594={'automation/work/release382assets/content/wayfarer/inspection594/workbay/materials/mi_d03_workbayb.uasset': '4ce1dfc23a2cf223b584d46045e606be0bd87de58daec13efb1564d9a6e57532', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00253.uasset': '5299f28de1ad803b060ded2612df4aa025a8aa76cb32d80b95cc3b26927c4c6e', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00254.uasset': 'b277ae54eb8e943630c5971dbb1bd32f047f85f37ddd66127ba375882208e06c', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00255.uasset': '9f3d7e6c328b39b3de37a6ae3ff29b880c7fe920f4786d57d7079abb2b69f162', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00256.uasset': 'be90882e7cb2bae595237495b33342d83a1f3534790602fa1638ed8adb2cb52c', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00257.uasset': '8239a409b5111c14472760f4661fe48a837a0b9e3dcf4bf6c2fdaf20a2b15a45', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00258.uasset': '6c729adae6a2a8e8a02bef53a8ad0f07681fb48fe719475db70e6e15b3bb47ae', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00259.uasset': 'f35f8a034d954eb8be9da3f9a907caa6088638c1531bfcfba4cb8a28b04423f1', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00260.uasset': '66744d3dc5f7312766a6311e3fb760c910116ba1180ea36476899fb8f497ffa4', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00261.uasset': '8dafd4d8b9f9c7cfb162cfee1f52b230ed4808ef6c973a58d1542ab6cef4d7fb', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00262.uasset': '1c408d5d3e2a4e7b74368dd5f702530adbe4a098d51512e1fcfdd5def809988b', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00263.uasset': '863117cae6230dff84ada860239d29b9ed8318ed80679a488aacfc1cc16e3597', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00264.uasset': '4c0f3616b848a1114702638029a91aeee438587b0866a12923ea174538cb53ed', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00265.uasset': '64156a0ff86f7cf390733002cb87997976d33107ba6f9d64029b07224010ce23', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00266.uasset': 'b648fb58a5c2024caa9c525b8dcc94f47c5508ce158977193be112dfb3723a72', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/meshes/part_00267.uasset': '077873271acc9cdbf308999543866c4af6995b9dbf8901915de67183a53bface', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/textures/t_d03_workbayb_basecolor.uasset': '80ae00a2612375178550b705f35c8479974702a0b95c429b5bde2dac82409793', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/textures/t_d03_workbayb_normal.uasset': '538b39f50c115bb98ea464453fc0da952ed3fb32bafbbe961d46b9a33d51da7e', 'automation/work/release382assets/content/wayfarer/inspection594/workbay/textures/t_d03_workbayb_orm.uasset': '6130e0ed3df0ca872d7742aea75c2f7d6868f0d935c0cd644219c3104774bcb0', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': '0f4264f112fb696c7d0aeee621f1960f617457ed177bfafe1a04d9511df904dc', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworkbay594.h': 'df8f678a4f14596845d416d16bdc5bc335b716fdf798da451febf32d38a61dfd'}
    if path in workbay594 and digest(LAB/str(name))==workbay594[path]: return 'visual'
    # MAIN598: verified static NoCollision equipment, private geometry and material only.
    serviceTools598={'automation/work/release382assets/content/wayfarer/inspection598/servicetools/materials/mi_k0103_toolsteel.uasset': 'feecb9e07646443dcc20d1500e252d75e628bcb404738ec3537e5bec77b00310', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01676.uasset': '293af05f856100103398fd2d7021a466c4bc4f4bfd6d4fdf96d3c6e341d99dd8', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01677.uasset': '4d6d8f1805ab2c5071feffbcbdbb46bcc231db241f6d3db4e8b8898c96d83af3', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01678.uasset': 'b36a82cde4a4fa462f1873b4371da6426bb5cab8e27bbbc76cf2516b488ebd4e', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01679.uasset': '5512334d04793a89f6b4180bfd093bb76ffd86005ed3a88ef2ed509ef4354ec3', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01680.uasset': '2ddebebbbb5dea6d04ffebc1623f7076fc5f16d569da8e48dcdc369b1ea46197', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01681.uasset': '974ed92da575b16294ac41d70911723ae7d88cc3320c54481378c37d0cfd962d', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01682.uasset': '19d8f79a6f03155e4e441d8ff1743d2d470e3d41be9594d9e0a329fc6d963916', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01683.uasset': '3c5db74d556f08cc172099ceedde7a040b71e353f1c19577271a26ecaae612e9', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01684.uasset': '1f5c3203720efd3fa8170117647f7162b8199c29e7208bb7772335eebdfdece9', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01685.uasset': '2306da729b92c21bd3c92a211eaa0cc7c087eb5e42edd79ea8c26394f85ea474', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01686.uasset': '288ca888308d9e9e427968a62adb6b9b580f0d05b9bdcf4432519d996143a163', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/meshes/part_01687.uasset': '2ba9dbac35ddaa2bec6fb0945b577979a5a0edd6cc109252d9ac09f29c83f404', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/textures/t_k0103_tools_bc.uasset': '2c52e4118f3862bc386f376fb54d332a517c24433b77251f3e3b11edef4377da', 'automation/work/release382assets/content/wayfarer/inspection598/servicetools/textures/t_k0103_tools_orm.uasset': 'd34279df7d642765b21ae3fcceea9260a988543dbcf9d5536727fc56ebb03f3d', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': '7540cd5eb1bcf0b417583d70f144ee3b4ac07a16877e19344815a255bde8fdda', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerservicetools598.h': 'b442e3e4f3a14c113b1b464603014c8a76b19b6d4824b2ae74d31793f9a8c573'}
    if path in serviceTools598 and digest(LAB/str(name))==serviceTools598[path]: return 'visual'
    # MAIN600: verified static NoCollision equipment, private geometry and material only.
    cockpit600={'automation/work/release382assets/content/wayfarer/inspection600/cockpit/materials/mi_k01_equipa.uasset': 'b8a653aa1011d8a4f80b5e7a5481d2e4e5c821c3daa1759bd6b4ae7d01c1344c', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00079.uasset': '6b2077fb0b50ed6e3e719c9874dfcdee1ce901d802c173409e2449e9de16d3bb', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00080.uasset': '2ffc0dad3b1f428b9b2c680e1facf0b916590179b2a48a4ea7889855a8c571a2', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00081.uasset': '314e95a08c7a68a9411c51eb011400907214c0456ad3cea842c32fa3a8237651', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00082.uasset': '688673db888f97aae6bac9dad690cc70d75fbe0e68e9a496918389d0e240dbfd', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00083.uasset': 'f1a5ab783feb974a43248094989d4ee5cdf7622c7498a99859e1da77261e8b26', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00084.uasset': 'cbd5a42c2dbaa40c2068c55cbf329ac8c455f8d486db3f0d29467acbaaf65c96', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00085.uasset': 'b694ac12ff7c753d80bb895dc33ee4d780dc3246bee56f026ca5a3dc1181a402', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00086.uasset': '284c54191a8d9357b0353cad3bfacaff92b717d7fb4935945965cde2a5f12a3f', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00087.uasset': '68cc62a9d0f93d53f054a0e4b2e9120b1841c2fb0b83357096abed9f788d9651', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00112.uasset': '59138ebebdf560f30a28e2bdb124bf87a23e463d2cb01ecaca81cc82c182d79e', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00113.uasset': 'e39fee0620cea376519add8f67ab8406dd421a9bdc26d5232a3d24af1047ea0a', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00114.uasset': '5619e59c72bba3121194a97fb97a35fb256927e0637d3f54bb45c0701a7c7f2b', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00115.uasset': '3004982a3b0525b646267e0e3782424460d547aa5a09f8f726cf58c9cce8dbac', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00116.uasset': 'f9c67ef7d8500a50e753b1a806a544080a12f34298eb7665478d6590365126aa', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00117.uasset': 'f2b94e92de826d3e78817bc30a158f064ba34a1846d33446ed668621a81e0c37', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00118.uasset': '11237901703bed38797ee61bef74f6044df9b290c48f0e10b7a78180bf887a07', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00119.uasset': 'e0b61c0dc0501242f94611d18faf03549be5c154aa1e471170e0ddcea8447276', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/meshes/part_00120.uasset': '98d647fc08758c0d4079007b4ea2b49b4fb2a08368085264eb000a8b538b39b2', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/textures/t_k01_equipa_basecolor.uasset': 'be9e16e6a9fa754ac694839b5532175199c0f859646f1848f0c97d0e064f6511', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/textures/t_k01_equipa_normal.uasset': 'fb9e5017e30bc0c7764b9417ae4c3f0283fa26c95148b5953c561786b5e495d5', 'automation/work/release382assets/content/wayfarer/inspection600/cockpit/textures/t_k01_equipa_orm.uasset': '07b3ee5f3d0916ddca8f2ccf61c43a512549982375bdd164204daa1735387bde', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': 'd54d923169cb61468252a3cd46ec4ad291eff2d703af7cb063ad06caed7b2cbc', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercockpit600.h': '51438d65bfef7018365a162a35dfcbbced41bd4bbc623470f1e2e02ea69ab6c4'}
    if path in cockpit600 and digest(LAB/str(name))==cockpit600[path]: return 'visual'
    # MAIN602: verified static NoCollision equipment, private geometry and material only.
    controls602={'automation/work/release382assets/content/wayfarer/inspection602/controls/materials/mi_k01_equipb.uasset': '73b270a6394287f84cff18144a368071def0cb0b23260cfad5a631deeacdc3eb', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00090.uasset': '4ec3363f68ad7621ca1873345e1c1185755d972e8377c60187e63a38e5686d6f', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00091.uasset': '4bf7a20c8c9d523282c46660d1f9cec4004f249814ff4260e6819d724e0ba9b2', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00092.uasset': 'b7977690c29e1c8a8068c5e4c90c1c73de4bd59f7ddb0e0b469ced6af2832db2', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00093.uasset': '0a9fbe712777ff4d791783e3dbce936a1aad55d8ba7cca4b3d66d8a379230852', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00101.uasset': '5c7e5bccf11b225024e45727e1d39ceac9afb99bc04621728fbaec6d0da278ce', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00102.uasset': 'c0257e36d764467f99f35e572e62a88e0807efcf68d53a3757f053fda646e1aa', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00103.uasset': 'e36232c1dd92c2cb753495c113e4720dd0a6cb525815abda85ef367c796817c7', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00104.uasset': 'c7fa1e8e59292d16a784a598ca31ea7816da09b0294d69aefcb7a0b76cd0b607', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00133.uasset': 'a74b6006923f9ae47e9f345ac2c749a7c40a97f4d9f453d57918150814203e41', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00134.uasset': '4f5e13d0b09651ce7aff1f553f8b59df024393e3e63158a6bd7701d48621a006', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00138.uasset': 'c790af3d28444a293101d66bee1d05f7da28f8d4750e121a7110d19d7841f8e1', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00139.uasset': 'c25a2afd8f6b133f1e5c01b6439e4a94188a4b26e247a518662bc01e30555327', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00140.uasset': 'bfaf3f733fe173fad319cc76ac605c50fc1e9de823b3310f33b6a3ce2e39340f', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00141.uasset': '84806ca17bdf5e8906966561eb458a2acfc96668c84d29710a5454e4c2ffb01a', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00142.uasset': '0c805e4ce3bdce519a2440d388fe0265533df552dae51a01fa7929750116fbb2', 'automation/work/release382assets/content/wayfarer/inspection602/controls/meshes/part_00143.uasset': '0cf9a56050e19c943fb5e2bbf7a0a6e9cf5a8215f6c018d5fd824647303709c4', 'automation/work/release382assets/content/wayfarer/inspection602/controls/textures/t_k01_equipb_basecolor.uasset': '18e8606a677df9a219c0e1ec910f0a57c10442ad9b9fc198b8c1659f60394a2a', 'automation/work/release382assets/content/wayfarer/inspection602/controls/textures/t_k01_equipb_normal.uasset': '896b116b0febcefc25e9f3ffdb6323ef919d826e051cba96d618c98edd821613', 'automation/work/release382assets/content/wayfarer/inspection602/controls/textures/t_k01_equipb_orm.uasset': '16674a6586ba0fda62a148736a141c0a7857f3ea025f36b994e9745c032e9532', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': '97ee18ba787ea75901b78a2d2cb712480e67b399c64aafc4f74e24170e2d1504', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercontrols602.h': '06a290789c215f47dc749d27c40a4f5103741fa84362a82b2a0abed29133b331'}
    if path in controls602 and digest(LAB/str(name))==controls602[path]: return 'visual'
    # MAIN603: verified static NoCollision equipment, private geometry and material only.
    console603={'automation/work/release382assets/content/wayfarer/inspection603/console/materials/mi_consoleshell.uasset': 'bf258aade86d3c96f9ace13e94a1ef086d4f025dc51d1017f6485872bc7132b0', 'automation/work/release382assets/content/wayfarer/inspection603/console/meshes/part_00076.uasset': 'a2c38ba6f3709f63ac0a8ac6eb94093c8127ce11928ff3d33eaf3a0da2195c84', 'automation/work/release382assets/content/wayfarer/inspection603/console/textures/t_consoleshell_b_basecolor.uasset': '8b7bc9a4deaf95012d42652d8c45b9d2f11173e88628a6cc462a5386ef056bc7', 'automation/work/release382assets/content/wayfarer/inspection603/console/textures/t_consoleshell_b_normal.uasset': 'c6f11beb1219868c71d479a952bb0639dfb411245aabfcb408afac8032de56be', 'automation/work/release382assets/content/wayfarer/inspection603/console/textures/t_consoleshell_b_orm.uasset': '0f96c56cde56a6babbd1119565535dfc3b3044519cabb46b8a984a028bff14ef', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': '1f7901c61c8d23ccbba59b7e6e24c77f9bf9e0f56f598aee86b79558829e2098', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerconsole603.h': '582444176ad4b91e092e08a074cc1fea55102e1d6b4443bbf41b4ef170749bec'}
    if path in console603 and digest(LAB/str(name))==console603[path]: return 'visual'
    # MAIN588: exact native-verified single hood material; all geometry/query unchanged.
    hood588={'automation/work/release382assets/content/wayfarer/inspection588/k01hood/materials/mi_k01hood588.uasset': '1acf61125836b1f37b80361bbfadf05197d888b9a383ed3592e4283506805831', 'automation/work/release382assets/content/wayfarer/inspection588/k01hood/meshes/part_02463.uasset': '8fa4c9e9edf25436d9589c919627847e899554e8f5a0a4d021a0bef94b136956', 'automation/work/release382assets/content/wayfarer/inspection588/k01hood/textures/t_k01hood588_bc.uasset': 'fee595dbe2e0b86fc7d394776374d67b63e7a712ab7ab6876f42c59f7494bba9', 'automation/work/release382assets/content/wayfarer/inspection588/k01hood/textures/t_k01hood588_orm.uasset': 'c2e273b52cbf9ddbe0d1fe75c829f1316133f7f56ac0250b3e7d672fafe0a387', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerexteriorpresentation411.h': '37d6b49fbd437501a16e82a839bd7160de6c73a7d15ba735df5b3061d2937719'}
    if path in hood588 and digest(LAB/str(name))==hood588[path]: return 'visual'
    # MAIN586: exact visual-only reuse22; original environment query/transform/context code kept.
    environment586={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerbeltenvironment.cpp': '8e9f6fb37229a9300e9302a909eeb7847000ade2cdc96baff449ca0ee4be8461'}
    if path in environment586 and digest(LAB/str(name))==environment586[path]: return 'visual'
    # MAIN584: exact single RockMain UV/private material; original query retained.
    rock584={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': 'd72bf37bd0a0b2304f680d78c8ae259d3c0b778a72529f02c5abe5104336958e', 'automation/work/release382assets/content/world428/rockmain583/materials/mi_w13_rockmain583_photo.uasset': '9e62dd756269453b9c1339f91afdcf8b4c2d6ad47aa0d56cac343aa9f892b011', 'automation/work/release382assets/content/world428/rockmain583/meshes/sm_w04_mine_rockmain.uasset': 'dc9b431fa6567966cb2d5909bf5a3774f37cf6c4b8894f4581ca40cb3a999600', 'automation/work/release382assets/content/world428/rockmain583/textures/t_w13_rockmain583_macro_m.uasset': 'e2629c87e77c289023b5cfdfeb2fa118beb4ee90a6b7d5895f6f0fe9363ccca7'}
    if path in rock584 and digest(LAB/str(name))==rock584[path]: return 'visual'
    # MAIN582: one exact native-verified private RockC visual; unchanged original query.
    rock582={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': '4aa3d5dab259a700023db2dca83d93efa7ff488499e519e8918f2dacc4b1ddec', 'automation/work/release382assets/content/world428/rockc579/materials/mi_w13_rockc579_photo.uasset': '51c3e614dfaf9e0a86c7f1614c68bbed7c67c28237813be64b1a3c2c9526dd5c', 'automation/work/release382assets/content/world428/rockc579/meshes/sm_w04_mine_rockc.uasset': '20517462983d041495716c48f8b9d32c97a4c8cc580644ee052e8b8964ae9cf6', 'automation/work/release382assets/content/world428/rockc579/textures/t_w13_rockc579_macro_m.uasset': 'fe8ad425e3f40210d37ec2bcded0b45ef38d191562c4c847bb29cafeba21fd2c'}
    if path in rock582 and digest(LAB/str(name))==rock582[path]: return 'visual'
    # MAIN578: exact native-verified geometry; only natural UV/private materials changed.
    rock578={'automation/work/release382assets/content/world428/rockmaterial578/materials/mi_w14_rockphoto.uasset': '27639da285a589be4a56d2c8a3f7f8b3dc019a694d5f4915fa74318348d6d6e6', 'automation/work/release382assets/content/world428/rockmaterial578/materials/m_w14_rocktwoscale.uasset': '5600b89bf864d1ab4b7a413d08a71bd759ac8eda919ed87691d0393fc7cea55b', 'automation/work/release382assets/content/world428/rockmaterial578/meshes/sm_w14_motherrock.uasset': '002085c9fdca48d09b7a7a085ac9b343866d859fd4390809e5bd200405f82c01', 'automation/work/release382assets/content/world428/rockmaterial578/textures/t_w14_rockmacro_m.uasset': 'b3103c4e8c7269ae75592a9d37cb0bbe3aced1ba0b5eb27b0c0b413f9db1a1eb', 'automation/work/release382assets/content/world428/rockmaterial578/textures/t_w14_rockphoto_bc.uasset': 'f6f218835b0a416c4ae2a18903a47ef04932ad766707d695f4d0a4686ec0f51c', 'automation/work/release382assets/content/world428/rockmaterial578/textures/t_w14_rockphoto_n.uasset': '0a528497bcecbefa5ea84216a1b679f21d9a1e6daff7a364cfcbfec259119645', 'automation/work/release382assets/content/world428/rockmaterial578/textures/t_w14_rockphoto_orm.uasset': '602050f5178ad1359551abbded44f066b17e6ec650b597ffbc662e01e83005ed', 'automation/evidence/rockmaterial578/assembly-candidate.json': '66a5cf3d60753d0ff4124475bc1472e767f839da201cd9a67f0d00dc5debf8eb'}
    if path in rock578 and digest(LAB/str(name))==rock578[path]: return 'visual'
    # MAIN577 r10: exact native-checked 160-face stern material change.
    stern577={'automation/work/release382assets/content/wayfarer/inspection577/k01stern/materials/mi_k01stern.uasset': '0ab6739ca6dd48b38432fa00262299de8c1f5a61ac9c580714bd902a1e3568c8', 'automation/work/release382assets/content/wayfarer/inspection577/k01stern/meshes/part_02484.uasset': '71c056852a75cdc1ac20f89a24f3c22ef37e6a0af6360e59f3527a8a223bd726', 'automation/work/release382assets/content/wayfarer/inspection577/k01stern/textures/t_k01stern_bc.uasset': '34f071381b0cb251184678c732f27917a6990478e01149197655acebe28c9904', 'automation/work/release382assets/content/wayfarer/inspection577/k01stern/textures/t_k01stern_orm.uasset': '066dbb23944d2e7e45e0cf015eda4e5f89175ff5f220678b93c9b41490ce66ee'}
    if path in stern577 and digest(LAB/str(name))==stern577[path]: return 'visual'
    # MAIN577 r9: exact native-checked UV/material-only private casings.
    drive577={'automation/work/release382assets/content/wayfarer/inspection577/k01drivematerials/materials/mi_k01drivecoat.uasset': '56e9764f49389b4d7192d9fe8d7810327ddfec149f28827443a807a4c0725286', 'automation/work/release382assets/content/wayfarer/inspection577/k01drivematerials/materials/mi_k01driveheat.uasset': 'a0979af4b3895ed928b610d7bda093147a3c7c8ed828e03defe7216a24f33376', 'automation/work/release382assets/content/wayfarer/inspection577/k01drivematerials/materials/mi_k01drivetrim.uasset': 'f6ce3d6f04d77e40de52dc080bb7db544d6e9fc8da4a5bd0b491e529f2a4852c', 'automation/work/release382assets/content/wayfarer/inspection577/k01drivematerials/meshes/part_02511.uasset': '8ffdce219a1aecb77e929362afbd3236f762a698ceb18cd147d092207715a9f4', 'automation/work/release382assets/content/wayfarer/inspection577/k01drivematerials/meshes/part_02512.uasset': '69ba6d44738199ec5269ec56a0b1e1b5877eaa2f00829da01367b324e9ec2809', 'automation/work/release382assets/content/wayfarer/inspection577/k01drivematerials/textures/t_k01drive_bc.uasset': '06edf4e4f72de2981f17752ad777ad1d64f32105e6857ad3e2dc205526a2d16e', 'automation/work/release382assets/content/wayfarer/inspection577/k01drivematerials/textures/t_k01drive_orm.uasset': 'e7337120a6aee0abca32438ca1b8526127975efcdd8790862df543b5c4ff00dc'}
    if path in drive577 and digest(LAB/str(name))==drive577[path]: return 'visual'
    # MAIN577 r7: one native-checked visual hull; original collision components unchanged.
    if path=='automation/work/release382assets/content/wayfarer/inspection577/k01largepanels/meshes/part_02484.uasset' and digest(LAB/str(name))=='979a7089732ad57277badbf6c32a7483203f21791a189f7e85cd4eeda9e81bbb': return 'visual'
    # MAIN577 r5: exactly two site-owned visual-only supports; existing queries retained.
    supports577={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': 'edb7c5c02d08054ad5a18e3ca49073aff3727fd673ab94e1cfeefe7f55eafd1b', 'automation/evidence/surface577/supports/assembly-candidate.json': 'fc64d2a125c9ef1ece6e13988d995d8402c22ee542eada4b7337715be024abaf'}
    if path in supports577 and digest(LAB/str(name))==supports577[path]: return 'navigation'
    # MAIN577 berth material only: same cube/contact/markings, one private material and tag.
    if path=='plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterports.cpp' and digest(LAB/str(name))=='d40306d4cc402b31745d09ac1d5a5a250dc4ef9ee52185b64af1d18cfaffea41': return 'visual'
    # MAIN571 reviewed startup/table: original assets, site-owned contacts, no route/save edits.
    environment571release={'content/world428/data/environment571.json': '50cd22f19985ffa566ac9469d16df6f4f21ec5e43bc9a1a321393ba9740a2292', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerbeltenvironment.cpp': 'b3270398071dc8d60131bac165bc8a4f66e167558f0cf78df9d24aebd31b750e', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': 'c16fe78d5abf88a71c51610529fd24ccf98894e4d1bce7d4723816d2a8cff720', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarergameruntime.cpp': '56bd1305865116f96d4975f5038d21687fd56baa59238116ffa66b8efeedd7a8', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerenvironment571audit.inl': 'f06316c85673dbd1f3014f542f184e7dc0706bb3bea56dd2f90499154cd33cce', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerpackageaudit.cpp': '8673452fed353aaf09521913763ded8066d5487fb4dccb0e1535857f0730f5c0'}
    if path in environment571release and (LAB/str(name)).is_file() and digest(LAB/str(name))==environment571release[path]: return 'navigation'
    # MAIN577 r2: two visual-asset fields only; original geometry/query rows retained.
    if path=='automation/evidence/surface577/assembly-equipment.json' and digest(LAB/str(name))=='4ce4033b8e6f7144d47946d79eef9566728d8f6243a0eed1db9a43991844f355': return 'navigation'
    # MAIN577 r1: two private visual skins; retained query meshes and one rock material revision.
    surface577r1={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': '52f9ed7d39c9283caae7ea172bcc58f8edb03d5a4da1a8c5f56f5b01e9a497d9', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': '211afceee86084089aaeb1d94c779c388a6ab63afc5ad3799482d03984fba24c', 'automation/evidence/surface577/assembly-combined.json': 'd262e5778327a36299d53852e869bdd0a117eb40632a8ec8aa62abf857e9c407'}
    if path in surface577r1 and digest(LAB/str(name))==surface577r1[path]: return 'navigation'
    # MAIN577: adoption receipt contains only content identity/evidence, no runtime configuration.
    if path=='automation/evidence/surface577/frozen-adoption.json': return 'workflow'
    # MAIN577: one same-transform mother-rock asset swap; original outer bounds retained.
    if path=='automation/evidence/surface577/assembly-candidate.json' and digest(LAB/str(name))=='4954f65959e0e34e30fd22bd3aabdcd696eb175714d09b6a6b7b420c116b96fe': return 'navigation'
    # MAIN576: one new native mother-rock row, all existing rows unchanged.
    if path=='automation/evidence/foundation574/assembly-candidate.json' and digest(LAB/str(name))=='5dcb4d691228e7888661f6f1835e0390ea88632f115594c5528b5925c646bc6d': return 'navigation'
    # MAIN571: site-scoped additive rock/query pairs, existing world/context ownership; no gameplay/save changes.
    environment571={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerbeltenvironment.cpp': '30d023d78012744a9ebae3e324458af4facc5e118d5b072465e6440eae47328a', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': '93331a6246163448ed4b5cfe405c7820bb6604060ba1c0f05a8b1e1aa38e4649'}
    if path in environment571 and (LAB/str(name)).is_file() and digest(LAB/str(name))==environment571[path]: return 'navigation'
    # MAIN570: only UV/material visual layers; original geometry and query components retained.
    rock570={'content/world428/finish568/mi_w13_minedeck.uasset': '8e9579013b6691e3d01794582f5a57de453cd2856a657d6c292c5b66d282df97', 'content/world428/finish568/mi_w13_rockloose.uasset': '8df14387e83b14e897db2736d0e6c1a82e68a57d0df50620e9517b45e3a7ea00', 'content/world428/finish568/mi_w13_rockmass.uasset': '1e1c6f826d408e0c1f0724d94834d10d65e40fc1a574510234afc8e2ad6c396b', 'content/world428/finish568/meshes/sm_w04_mine_boulder.uasset': 'e9a196b5767a30a72a7a41a3e33b33f2c9ea6fb7dabccf327c22c445af28a379', 'content/world428/finish568/meshes/sm_w04_mine_decknorth.uasset': '88a957c4c58c0a5a04b459ca245237d00c0be90da1c9a9ab181afe0500ddfea0', 'content/world428/finish568/meshes/sm_w04_mine_decksouth.uasset': '0d9f0f303475dff701a22cee5eb20de252714177ff7aeb50d4bc18120c774ccc', 'content/world428/finish568/meshes/sm_w04_mine_rockb.uasset': '17b58f882dc84130ba67fbd62859a580e032f7f9f66a8e5d492e350f0f7c8529', 'content/world428/finish568/meshes/sm_w04_mine_rockc.uasset': '4754c2e9c789f0ec6910adb9f085e2845de2f14099694eba239cad0e701edf0d', 'content/world428/finish568/meshes/sm_w04_mine_rockmain.uasset': '7c969b855e1d2e481dac689becc5b5dfd0cfad2bea68ea0e0255c9ad1af1981c', 'content/world428/finish568/textures/t_w13_beltrock_bc.uasset': 'ba509ffa948d43f4cf078c467451dffd40c008385d7105b5e046e8b6d4b219b5', 'content/world428/finish568/textures/t_w13_beltrock_n.uasset': '21ebcb7e8fb8985bff598cb90d7ed1c41755d77b7cc6a96a1ea88fb32e24694e', 'content/world428/finish568/textures/t_w13_beltrock_orm.uasset': 'd1bd3e26d7d1779465bbcf89e4a70633ca41c85073bbe9c695af14302249f5f0', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': '6ca13333ec810af4352482cf7882d6a6d519f442f1a41e4ace9908cb761b873d', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': 'a6bc766ef7109dfa82e9f5b13ba48d6ba7939c909da4f7531099ab189395a307', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarergameruntime.cpp': '18e172cbf90bac52679f54731a1b98d8b3cd802c225f730aa2e30e6bf1ca9a77', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerrock570audit.inl': 'a21376caf5356da19612ed326304de49e32afc18fdac86ee231c65411fa67e2f', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerpackageaudit.cpp': '26c0fcc93b26fed596179d202f54cbfddfb7456e11a94d0347579d31823dd590'}
    if path in rock570 and (LAB/str(name)).is_file() and digest(LAB/str(name))==rock570[path]: return 'visual'
    # MAIN569: only K01 default orbit distance changes; no input, route, collision or save changes.
    framing569={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercharacter.cpp': '4f5241a4ddfb4cccdb1444d63ca4e3fe2691bdb5a399622083f564eeae9ce322', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarercharacter.h': '3212ce5e43fb89ffd3741a87e3c12a50f8be90d35d0f715bff2b305d436bd51f'}
    if path in framing569 and (LAB/str(name)).is_file() and digest(LAB/str(name))==framing569[path]: return 'navigation'
    # MAIN566: private mine skins; original query colliders retained.
    mine566={'content/world428/finish563/mi_w11_cutface.uasset': 'fd619ed041d5e104464d4cba14d5b501c9b0952967d515772cf79150918f8f43', 'content/world428/finish563/mi_w11_mineframe.uasset': '4f5c0a7b5d3dba5d8a0ca07114e326d86c6ade814a851e26f9b33bb863826509', 'content/world428/finish563/mi_w11_mineshell.uasset': '290baefff9d84218d8769ff797eb30b64278f80cde1dbf54becc52e93b4a19d2', 'content/world428/finish563/meshes/sm_w04_mine_conveyor.uasset': 'b45dabfee85345d3f2b6989dcba37305c275201ef73a659c9a70c44f5bffd9e6', 'content/world428/finish563/meshes/sm_w04_mine_crusher.uasset': 'ed3593dc08bdd952bd7339bfa07a57332b353bbbec6152ec652c016daaf5b653', 'content/world428/finish563/meshes/sm_w04_mine_cutface.uasset': '2930e50db2a0937babae3ddb23d79cb748ed9b313972a58711fbadf6be9a163a', 'content/world428/finish563/meshes/sm_w04_mine_derrick.uasset': '69b58013ca19f614070b2ee0ee6b16f58c5efb9596f89bc0184a9db2a1c73ca8', 'content/world428/finish563/meshes/sm_w04_mine_loadergantry.uasset': '0e044e6d230c0bf99c405ba90730f06c900e5870b813957ebc9578e62b481897', 'content/world428/finish563/meshes/sm_w04_mine_orebin.uasset': 'c7028124ed1a0e5bd13ac715d69248b106abf2f0441cbc43a543970e67485449', 'content/world428/finish563/textures/t_w04_rock_bc.uasset': 'a255249f8c0bf34b497bc77181ead953f9276f7c47b440e8d42c751002437e88', 'content/world428/finish563/textures/t_w04_rock_n.uasset': '7ab33763cc7ebf8d3d2051e22878869c9706c18fab07d9981f3af6e71515a9c4', 'content/world428/finish563/textures/t_w04_rock_orm.uasset': '2641825162e1b02891795c0e1af2f5638eae4c6a0c6ade32823ca04a1aef4611', 'content/world428/finish563/textures/t_w11_mineworksite_bc.uasset': '4d4c9b8076dc430a4995c166cd7c04408c183ad906c4306eecf90659b37f0737', 'content/world428/finish563/textures/t_w11_mineworksite_n.uasset': '01831734d3dc1528b6a0aef88f8a037cedea949cabd1aaeb3b49076dea79d151', 'content/world428/finish563/textures/t_w11_mineworksite_orm.uasset': '23be850055bf138106ea4db5d55b79b88d85873e7c33cb91a50743f6b1cee5f9', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': 'ef6a8723e66a1dfa3c9940df4e961cb67c5c4675781ff31c4275b3a71c662c20', 'tools/mine563/runtime.inl': '6b600dba9599709d6e38059204ff99113f501ac45bd561cc2e49b5c3dc3d0d85', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': '07314f85757103f83d49c88e0be01af7a9ce9e4987521681cca145e3c13e07dd', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarergameruntime.cpp': '103df1e730471aa11f6a45f67fbc2c77996c3402fd8679caad9c433008cd8716', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarermine566audit.inl': 'c02040ce49b8bc75b63a295ebf5581cec0d853bcdd8dca5f16214bafe0a2c947', 'tools/mine563/observer.inl': 'c02040ce49b8bc75b63a295ebf5581cec0d853bcdd8dca5f16214bafe0a2c947', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerpackageaudit.cpp': '820e19e4e33b81208f6a1683d4718df220af06c428f0660a4b75b095a027587a'}
    if path in mine566 and (LAB/str(name)).is_file() and digest(LAB/str(name))==mine566[path]: return 'visual'
    # MAIN567: private mine skins; original query colliders retained.
    relay567={'content/world428/finish565/mi_w12_deckwreck.uasset': 'a1b80533baf08fa8c67be27746ad4381467651a7f16cab30c03f68740ad8d0b5', 'content/world428/finish565/mi_w12_relayarray.uasset': '78ad7fe567fd87083f1c69235f1be025eeaa96df0be1e82018b29031f804ed79', 'content/world428/finish565/mi_w12_relayframe.uasset': '73593801d4325a2d114d273bf394d6fd434468c34d10682cbd22afde14f9a34d', 'content/world428/finish565/mi_w12_relaystructure.uasset': 'c25535c09f75408d93a043101748af8d976cca687dd01dbebfee08540ba6dc6e', 'content/world428/finish565/meshes/sm_w04_relay_deckwreck.uasset': '54708c44f4e03ed4b2070e91570d7e8773d2c044817cb4a802700d6e2d34efd3', 'content/world428/finish565/meshes/sm_w04_relay_recoverycradle.uasset': '8475b5a4de4be2894ceedae0f9bf1cfed20213276833275cee60cc607e6bf77c', 'content/world428/finish565/meshes/sm_w04_relay_spinesegment.uasset': 'b0c874482f52dbb0a256deefa5f98d18b93451ac0be83c75f884c5c93cffdbc6', 'content/world428/finish565/meshes/sm_w04_relay_tornpanel.uasset': '0b1f7de1257775e2aaab91f19ffff358c57adc4e9650b9adec78d95dd5368ea3', 'content/world428/finish565/meshes/sm_w06_relay_arrayrestored.uasset': 'e330c2bafbcd12da98e10444a7f901a90a50c180659b9fcb1deaa420836cc391', 'content/world428/finish565/textures/t_w12_relay_bc.uasset': '06d4ab80bef2ae2acb18a5ada0370517cb470512434b60a11bcf03ca206beb39', 'content/world428/finish565/textures/t_w12_relay_n.uasset': '54a5669d31a77f42c3a3737e831b5d3f3ab98aef9de8f18abaa16a3b39b752af', 'content/world428/finish565/textures/t_w12_relay_orm.uasset': 'b193e02829ca706ed349eedc7a1b13d0b9da7e41d05941e2e48e101d98cbb1ef', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': 'c61b00560f1fb38318e9da0e0ccdd2db76765fdd5fce1654958464fd141ad442', 'tools/relay565/runtime.inl': '5761d77fef0da52fb75f499935d184ab2fea2455ae4ad8483e41ea348a8e5f94', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': '796a473c2f3197a55dc7b5abc4c0d388d85889770a0f3e3c6afefbaa93be38ea', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarergameruntime.cpp': 'eba8e4e3e1720bd4dba9b011f7cf2ccdc54723762609745aa7b89996c6779ce4', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerrelay567audit.inl': '0467c80c50de72e9138bdac400f41dc6e104b6900362065a576a055a62817e22', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterrouteaudit.inl': '026d35fae7fb2ae5a23545a2da39bd1451d75d71bfab3823910083d499991069', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerpackageaudit.cpp': '9b565ff3d0584d3981760678829370099c82cfdfb0e9b2f0b44546a3ee60ea84'}
    if path in relay567 and (LAB/str(name)).is_file() and digest(LAB/str(name))==relay567[path]: return 'visual'
    # MAIN564: reviewed private skins with original query colliders retained.
    outer564={'content/world428/finish561/mi_w10_deck.uasset': '3789ed6f586a41d6ca4014344ff4e3f294495c90f2d8327b72f726947c55f649', 'content/world428/finish561/mi_w10_frame.uasset': '9b1d9c551f73c8ac746204dc535e2083ad23cd2a6625a44eccc386bca2792c4a', 'content/world428/finish561/mi_w10_hubpaint.uasset': '6a07ff83e306e2d015bf9bac7a5d81164a365aae9d39a35c78ababd492b7c576', 'content/world428/finish561/meshes/sm_w04_hub_cargobay.uasset': '435c8cd1d4a4e2675bbec7b1ce755aa16a7a702cfe2c0ae01cf2c22970f9d8e4', 'content/world428/finish561/meshes/sm_w04_hub_connector.uasset': '920e3f240577135fdf5b604483e2e95b33438ea2a15d0abeacf586fb70474085', 'content/world428/finish561/meshes/sm_w04_hub_decknorth.uasset': '5620304811bd5891452058826b69f1ac480c3a7d0b8d7e6e7db3f2ca0245342f', 'content/world428/finish561/meshes/sm_w04_hub_decksouth.uasset': '202ad3e6ef231d6e547f3ccc8d04d7f2def251572f8905715fe1aeda07a2a306', 'content/world428/finish561/meshes/sm_w04_hub_spine.uasset': '37e83cdc8b1730f22f0d991579a93ff6656d16cfff68d321b34550953c6ef182', 'content/world428/finish561/meshes/sm_w04_hub_supplyarm.uasset': '5e49456db0f15704eb72c6c5a6abdf5df17e88d2b74cd17be6175342a3f0fbb0', 'content/world428/finish561/meshes/sm_w04_hub_terminal.uasset': '39bd97dfe23387e167d83efc93b32a61672235f024bd6ad87b8cc6de64fe6726', 'content/world428/finish561/meshes/sm_w04_hub_tower.uasset': '696c6be3f1d1f0eefae65161de149a30c61d65504dcba25fb80d0dee41decaab', 'content/world428/finish561/textures/t_w10_deck_bc.uasset': 'd4cc172af7c6cfdc01a2048c605a1b07d01f640fa8adc5cf7197c563b8a3a677', 'content/world428/finish561/textures/t_w10_deck_orm.uasset': '2f6de5069bd804355dfd5bf892a9599b6337d1ed4e70dc7c9107a4bfd93eb38a', 'content/world428/finish561/textures/t_w10_hubexterior_bc.uasset': '9a267cf5692740181ee94399753997e28835336dc0141b0693d9d63c0daef222', 'content/world428/finish561/textures/t_w10_hubexterior_n.uasset': '37ff3fd0bc1a13c208f6639939e54178eaff342eafdf251d4facd0972fc44973', 'content/world428/finish561/textures/t_w10_hubexterior_orm.uasset': 'd559d4a5791f7f7c1dfd4c450e5bab4ab349c4f002bac0b8a23a4355ca18c006', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouterart.cpp': 'fd0851c1fefd62c39e0e41d95e4d60e4f75bd1eabe5c672284b3b3c24ccdf327', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': '86451fa4206bf1699ae01f34abf7670c67b44953b37c65d79758a4b032ece3c5', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarergameruntime.cpp': 'ebe98ad34f4a4e4d8b96832fed42fc5cac6b3215b04c37f5bc1017bdeab2bed0', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerouter564audit.inl': 'dea884ca29395f16149428bda97edcf370c0ac12ea936733c26b039f2c477bb7', 'tools/outer561/observer.inl': 'dea884ca29395f16149428bda97edcf370c0ac12ea936733c26b039f2c477bb7', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerpackageaudit.cpp': '46efe4aed7415a33785e607d928931a1af67a3c61a91b2d6835cc7fb11474586'}
    if path in outer564 and (LAB/str(name)).is_file() and digest(LAB/str(name))==outer564[path]: return 'visual'
    # MAIN560: exact native-reviewed north visual meshes and asset-path-only assembly.
    station560={'content/station434/finish559/meshes/sm_w05_airlock_walls.uasset': '453a6ee3bfbb1ee38b78ea6c9ded0370bfab61d851771cabe6c22cdc5a20751d', 'content/station434/finish559/meshes/sm_w05_ceiling_airlock.uasset': '70e8648f068ca654114078c8a831d85462c101904c60537d45febfb686cef4bf', 'content/station434/finish559/meshes/sm_w05_ceiling_hall.uasset': '7738c743804c84655a50dca8465806d7367d8482c188114ba11c04a5037d97d8', 'content/station434/finish559/meshes/sm_w05_ceiling_spine.uasset': '24f3b40e614356540ecd47a30bed173361ea96b7d321f9fdca91a9b67e3b30e1', 'content/station434/finish559/meshes/sm_w05_counter.uasset': 'a613910beaf377f26eb60b48a7eded59d077901f2f3530c9cb00507473bd4b26', 'content/station434/finish559/meshes/sm_w05_counterbackboard.uasset': '319dbe99c06fe761808d95b8954c5deff046118bac50af884a7c64dec4febb08', 'content/station434/finish559/meshes/sm_w05_floor_connector.uasset': '009bfe7892365805cb6d160c16460005a8ba0ea7636e578a1a291ea126c5978f', 'content/station434/finish559/meshes/sm_w05_floor_interior.uasset': '679a6164f36fd7a6cd07ee2110a08ddcfd6e40aa0b89d0d1ae248f602e9a8fbe', 'content/station434/finish559/meshes/sm_w05_hall_walls.uasset': 'b4ea0a4b226cea5681cd5701f377888aa917f4f5b57b119428f9cccfccdcc5dc', 'content/station434/finish559/meshes/sm_w05_spine_walls.uasset': 'c69a88d4e3244795f281ea9e3fa116843f22e95b5ae59aa3a4ece4a6ac0cf9bb', 'content/station434/finish559/meshes/sm_w05_supplybooth.uasset': '167df36f917cb7722945636d2353e0f0f2ed6d89317221dbaae0041d9e729b3a', 'content/station434/finish559/meshes/sm_w09_signblade_berth.uasset': 'a689fdc9cb80b630ee38b8058a67e17a788c3d820690a9f2ab1a5b9f9924d31c', 'content/station434/finish559/meshes/sm_w09_signblade_supply.uasset': '04bc9cb7bf9b33e0bef75079644054c4dfb0973fb75f4dcb3824542050370d8c', 'content/station434/finish559/meshes/sm_w09_signblade_trade.uasset': '47938952df1fa4062840a4445f1cff37bddd0abcfeee498c792b1c6245dd0eda', 'content/station434/data/assembly.json': '9b1b8386a0135a319eef6b47b1886d169eedce0d7f99ddf71f38ea5b361cfdc7', 'content/station434/data/assembly-before559.json': '5d3fd0a5e8d084ffe82dead3347848eb04cd37579f79f41abfed8b17604a456a', 'content/station434/finish559/mi_w09_floor.uasset': 'e8a7d74945ccf28ef145f7e85b5a69c23ebcd07a042c0eedf86329f4b4d54321', 'content/station434/finish559/mi_w09_hubinterior.uasset': '44653c8408358faca6177bf2e7b7a4f8c5a7bd1460011637db602d9b834032bc', 'content/station434/finish559/mi_w09_servicewarm.uasset': '2bebe159f7dea5b920ef9a91ea0b1c5555dca89f4c77aa27bff4a9a010cbc49e', 'content/station434/finish559/mi_w09_sign_berth.uasset': '77d9c8f30fbb254838ebb1cdaf38d1b34b259c04cef108234b0a6eaa0c41462b', 'content/station434/finish559/mi_w09_sign_supply.uasset': 'd0af7d71109128dfd3d63faf91871dc1fb9414a314bb42a23640bf90a916a322', 'content/station434/finish559/mi_w09_sign_trade.uasset': 'fbeeb85d19d5397caa198e261dde92fff0a9864c1932e46a444cd746d6780a5f', 'content/station434/finish559/textures/t_w05_floor_bc.uasset': '6bdc05f7283d1577ea0e85702e464c701ea4db0ed08d58a236b8cd9f4fc69b10', 'content/station434/finish559/textures/t_w05_floor_n.uasset': '2a385eea460b46121afd33e2e9865253b23b20339d94ae328ad58ea7b726c4f6', 'content/station434/finish559/textures/t_w05_floor_orm.uasset': '618e28a7e66d5940c57949605f4ba7476944c8d99f07109a14f0745051719b39', 'content/station434/finish559/textures/t_w09_hubinterior_bc.uasset': '71f863dec4f1f769d5eca60be30d62f5da5b803af45333ae2f760b0432b9accf', 'content/station434/finish559/textures/t_w09_hubinterior_n.uasset': 'e67c0862ffdc10f259a696d3392458ccb12cbf9947f52ba5965aeccd0c133df3', 'content/station434/finish559/textures/t_w09_hubinterior_orm.uasset': '8bd93999131da3b4954c1450ce4283a35329c5562c963de573f65320dbaaa766', 'content/station434/finish559/textures/t_w09_signs_bc.uasset': '1dd923a84a25ead9cac1b22c60358c66e8e9e99da9fa82c7b42bca4b0e8c2687'}
    if path in station560 and (LAB/str(name)).is_file() and digest(LAB/str(name))==station560[path]: return 'visual'
    # MAIN558: exact isolated-native-verified static haven visual actors only.
    hangar558={'content/wayfarer/hangar556/meshes/sm_w08_wpart_00349.uasset': 'f15ae034281d7960a50d3b4305ca8df440e821139ec763ef199823552d1cef87', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00352.uasset': 'b01514850d3a6df0368497bec14e51a5592eccb0f940ae9b6eebb78799490d44', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00355.uasset': '2217333bbdf3ce2bf6c6784115e893833118b8da8e062cf38c112da8691fa5ab', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00370.uasset': '2efbb045256f4f8d9f278885081a6fe7a093ad0a59cfa40415d698eaefda18b8', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00376.uasset': '18c6e085cb68a51c67b402c4bd45478e271a9039cd8ebb010060d3e57ee6f3ce', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00385.uasset': '3c81b54cfdc2e61a6a149ae161cf77f555b20521ac6f959f804e787eeb394d91', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00391.uasset': '7951feead082382aa930520e8dc34301fc3c5f047a2dfbc453ae8889b4d35be1', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00397.uasset': '5b1d17fce80a8b0905810e52b5fe88de0c44a2a450d47d2007e65c6dd8b9a38c', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00403.uasset': 'cfe9ddddef2bdb176ecf8710b7e49fbf40512cbb633f03950a9fa5b6c6b6543c', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00409.uasset': '34ce6b7e67eb71b6f8deef5ed3fde5ba652bd545c60c003179c68d9b8ec5667e', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00415.uasset': '15edbdfb085b5846fc109c34b84d72a3da9fd4b0f5d0f2dc723b81db310bcda8', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00426.uasset': 'fc5e85493cbe26f1d9a2145245eb26b74864651fff5f7a808c0ea165beec2522', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00643.uasset': 'a1d5f2bdc879bdd358cb55839d860b262ab2edd827402fea18822a2f23bc9ed2', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00658.uasset': '575ee7b4f91c2b4afee896ead9850b71cfa8f7c5d9a0844da530f310d0dc4b6d', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00664.uasset': '9833d67dc30a4bfbf37fae4f2c494b8741a9a5126445a53344ec114105598484', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00670.uasset': '692812287ed1eaa8f4ff606c5996d19287e8dcb8eab8dbabff962f22d01a00f1', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00673.uasset': 'adfdae5ba96abbfbf7709ecd13ca2781e84610afa537b5989cc625ea75b886e5', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00676.uasset': 'af362a8a4939ee91a8f892b80601b7b39f89f3479c56509a54d400b71358ba86', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00679.uasset': '45fb6bfdcd58c30ad5406b4653164adc0895258139e4df1da4424b2f7d357675', 'content/wayfarer/hangar556/meshes/sm_w08_wpart_00682.uasset': '2693f35ff200d0251d44ceb424d57061981c625a16278545cd243df824eed5de', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworld.cpp': '17bfa34a26f1103f077333d4859595191a4f2215404109717e1812e84c13a8e5'}
    if path in hangar558 and (LAB/str(name)).is_file() and digest(LAB/str(name))==hangar558[path]: return 'visual'
    # MAIN554: exact opt-in velocity encoding; no gameplay or AA method changes.
    if path=='config/defaultengine.ini' and digest(LAB/str(name))=='fcb9d1b8e8d144c6a4e53b270bb1dab5b75b1414301beab82d352266b44c28ee': return 'visual'
    # MAIN552: only camera-relative background projection after current camera update.
    route552={'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworldreference.h': 'ba4e602f6fa3ff9f1cef97856782c94ccae90a4adb448e9e396295e432876290', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworldreference.cpp': '64fb68d36ae8bff0d8304a0f3d3d33bb7023071a6a076392cea66420e04ff98c'}
    if path in route552 and (LAB/str(name)).is_file() and digest(LAB/str(name))==route552[path]: return 'visual'
    # MAIN548: current dynamic glyph selection retained by existing stellar context owner.
    greenhouse548={'content/wayfarer/greenhouse546/sm_w07_greenhousesign_recovered.uasset': '5803e14460160081e2449fbaa92247886148f7488668e479578d15bc66dad9ee', 'content/wayfarer/greenhouse546/sm_w07_greenhousesign_restoring.uasset': '49155eb85b41b92ac62a0cb34f0d017e713310bbde61c13f6df5b1575d07c508', 'content/wayfarer/greenhouse546/sm_w07_greenhousesign_shortage.uasset': '54899741aa79b5c88bc92b04c44ed8c3715c22ed0158df6c2f59136acefbdce0', 'content/wayfarer/greenhouse546/sm_w07_greenhousesign_title.uasset': '1b2a469ab9d103ed3f86871091b00667cf1256019428f1beefa25d1053493ca6', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': '1b14ea47fd6586f2fb3286b2b8b06ca3d688da0ec6c5d047193a27a8753d0687', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworld.cpp': '7e475509f4023b6a273015fc9e4bef9d88a1384f76ea518d35236e8390b3a901', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarersurfaceart.cpp': 'd2c004ca03ddd27d84f68e9831c9dd5457e6dc9099f8c8ea515af18547fe8c56'}
    if path in greenhouse548 and (LAB/str(name)).is_file() and digest(LAB/str(name))==greenhouse548[path]: return 'visual'
    # MAIN546: four no-collision native glyphs and exact read-only frontier visibility.
    greenhouse546={'content/wayfarer/greenhouse546/sm_w07_greenhousesign_recovered.uasset': '5803e14460160081e2449fbaa92247886148f7488668e479578d15bc66dad9ee', 'content/wayfarer/greenhouse546/sm_w07_greenhousesign_restoring.uasset': '49155eb85b41b92ac62a0cb34f0d017e713310bbde61c13f6df5b1575d07c508', 'content/wayfarer/greenhouse546/sm_w07_greenhousesign_shortage.uasset': '54899741aa79b5c88bc92b04c44ed8c3715c22ed0158df6c2f59136acefbdce0', 'content/wayfarer/greenhouse546/sm_w07_greenhousesign_title.uasset': '1b2a469ab9d103ed3f86871091b00667cf1256019428f1beefa25d1053493ca6', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerworld.h': '1b14ea47fd6586f2fb3286b2b8b06ca3d688da0ec6c5d047193a27a8753d0687', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworld.cpp': '7e475509f4023b6a273015fc9e4bef9d88a1384f76ea518d35236e8390b3a901', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarersurfaceart.cpp': '8a9569084e9e46193a66fed8b410bac260f3ba4e32e54e408c74c463755b468b'}
    if path in greenhouse546 and (LAB/str(name)).is_file() and digest(LAB/str(name))==greenhouse546[path]: return 'visual'
    # MAIN544: five native-verified UV/material-only visual meshes and exact startup binding.
    meadow544={'content/wayfarer/meadow540/meshes/sm_w07_wpart_01464.uasset': '8b616238562ff9c3a4449d3265bb28d5f5c4fd05f18a1582d411ae3badb0079f', 'content/wayfarer/meadow540/meshes/sm_w07_wpart_01475.uasset': 'eab361d4f9257777a38d1d81f53cb15841aac3e3bc5da6a704b48903d66992aa', 'content/wayfarer/meadow540/meshes/sm_w07_wpart_01480.uasset': '286d077f2e004f1f3d96ed89013bfdba83d90c3f513a52811e2a761b5e2a48b0', 'content/wayfarer/meadow540/meshes/sm_w07_wpart_01481.uasset': 'b5f19c9cb91193631f66c81ad52838e98f686be30a0a9a64e5f5d311d4ea19c2', 'content/wayfarer/meadow540/meshes/sm_w07_wpart_01483.uasset': '0b2cf7aacb7f7290c57692dd9fc2aa0d5fed285281dcc41991e1270f7c112b1a', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworld.cpp': '0ce8c3cdfd730c42e68248d4b259e95e6d714714c917a720aea1acf98fba5fae'}
    if path in meadow544 and (LAB/str(name)).is_file() and digest(LAB/str(name))==meadow544[path]: return 'visual'
    # MAIN539: exact reviewed ConfigureVesselSeat default distance and read-only inspection getter.
    framing539={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercharacter.cpp': '7fd6a0078813a751f087caca6c85bbbc9dc7a99e9ec0d71a3347d4b29d2869e4', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarercharacter.h': 'f270f3cca9e7bb49dcc2129f7b45ecad4931dddc5c053db8ec959a6e350dfa17'}
    if path in framing539 and (LAB/str(name)).is_file() and digest(LAB/str(name))==framing539[path]: return 'navigation'
    # MAIN480 UV/material-only copies; any later byte change falls back to normal classification.
    material480={'content/wayfarer/inspection471/c03exterior/meshes/sm_c03_cargodoor_aft.uasset': 'a8735033f39c2d482e2b5746101199e92c17fe617f1be3619d2373a86c96e47a', 'content/wayfarer/inspection471/c03exterior/meshes/sm_c03_cargodoor_fore.uasset': 'c152bb4b266745b7c035d428107d4fe6d056a5628d8bb8f9b497660c6cf34756', 'content/wayfarer/inspection471/c03exterior/meshes/sm_c03_hull.uasset': '3c59aed5ca747fdcfd55155f17efad965e1006e457313e6acfae0bd405918975', 'content/vessels/c03/bindings.json': '415f1f8b91b2d0b811ddba23fd55f70eaa186da3aa6e52422d372cdba9383869'}
    if path in material480 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==material480[path]: return 'visual'
    # MAIN483 native + two-resolution accepted visual changes; exact bytes only.
    cabin483={'content/wayfarer/inspection472/c03interior/meshes/sm_c03_cooling_a.uasset': 'adcbc89bdadb564603d8d407d69fcf8636b457c7fb17e31083b2b3868abddfbd', 'content/wayfarer/inspection472/c03interior/meshes/sm_c03_cooling_b.uasset': '5ea018b4c7e1ab1ee91f0b3a08b71f443fe9fc772c7db5cb76f772b64f14bbe4', 'content/wayfarer/inspection472/c03interior/meshes/sm_c03_deck.uasset': '9f42fce97780c8136cc3b6f35a93ba680c3d6c1750584ca0b5bfe36488ab15c8', 'content/wayfarer/inspection472/c03interior/meshes/sm_c03_interior.uasset': '34840148789c75f881f2cf11a8409e09729be4c49b4b6a362da9a6cf59056ffd', 'content/wayfarer/inspection482/wear/meshes/sm_c03_cargodoor_aft.uasset': '9e32de8ab2beae15c266f3fcb400a3d40f943ff4563c98cf5a6a8f72ddd2ff47', 'content/wayfarer/inspection482/wear/meshes/sm_c03_cargodoor_fore.uasset': '2fc0d6d88b5ac94169ea2f5ab1f24621d410d6846bd889788ce29da059f04e5f', 'content/wayfarer/inspection482/wear/meshes/sm_c03_hull.uasset': '89024c4ce6e8c3acc2e27741cb7777004305386c1941a888c04897df1b3974f7', 'content/wayfarer/inspection483/sm_c03_airlockstair.uasset': 'fc8d91d0f6ce3dd1347de340f8eae1a3be1a482c5d84abc12e156859fd04c84d', 'content/wayfarer/inspection483/sm_c03_airlockstair_lower.uasset': 'b5ca088e9eec87bdf78488f25d9d2932d1aa5de8c265b0f9e9348e95453196cd', 'content/vessels/c03/bindings.json': '6334371fda4b57991552076ab9584122349d58d7ca1943041673428da0a624ab', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarervesselinterior.cpp': 'eea933bb5652269aa1ad70b83da06e36adb4649414ecb4a1daa47a51fd30a3f7', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarercabinpresentation.cpp': 'e21a0754b54c7775a511c07e425420c18fb0c675085b4e1a81d3da0b5b3bbdf4', 'content/wayfarer/inspection482/fixtures/sm_c03_fixture_panel.uasset': '1bf8cccd19fa28a8f82b35d26bdd65a722e179cbb315d26c10d5f10cf84d0591', 'content/wayfarer/inspection482/fixtures/sm_c03_fixture_task.uasset': '745349b7d492af65aea19b9c6a6a766dd90a1e3a04629040e3edb9770019d642', 'content/wayfarer/inspection483/sm_c03_fixture_panelthin.uasset': '32497f3fa188f5b5f99a519af9af9f077a2d0fff5d164b4c54c2ba7f1b78dff4'}
    if path in cabin483 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==cabin483[path]: return 'visual'
    # MAIN501: independently reviewed light-only code and UV-only meshes; exact bytes.
    hall501={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarervesselinterior.cpp': 'ddf452d74763536db8209467b85fed70f6b4c65f0bc7e732182d8aad439b5bce', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerstationinterior.cpp': 'b61f01ef8033a0d3054306085409b0f20640102669bc8a22d024310a6238e96c', 'content/industrial495/data/assembly.json': 'b5e807479755e0905a5836cb54adc0184df9ef78e87ffb32cf55517ee3c9ae46', 'content/industrial495/interior/sm_w06i_hallfloor.uasset': '3f28c13bd719885fbbb8c3b92af17f2a356d7e0c981081d797f0a98909615463', 'content/industrial495/interior/sm_w06i_hallwalls.uasset': '3bf2d5e7fde8fc2733fac1003c6b059e2f00332a15f8e50a1b08a099dc1bb7df'}
    if path in hall501 and (LAB/str(name)).is_file() and digest(LAB/str(name))==hall501[path]: return 'visual'
    signs502={'content/industrial495/interior/sm_w06i_signblade_berth.uasset': 'cbd18a98503075f1b3ebeae626e43c637cda2e3599edfe43c33aa1b80e6168cd', 'content/industrial495/interior/sm_w06i_signblade_trade.uasset': '9b4428bdaedc1ebec05d5d0fbce793e337728fa43480af83bd2a4f8b46b05e3c', 'content/industrial495/materials/mi_w06i_sign.uasset': 'c8e6ad55c212f8b5c443ac2b911d988008a41306d7b6fee90b14e3448690a25f', 'content/industrial495/textures/t_w06i_signs_bc.uasset': '6d61981873f7f691b6d82dd4a1a7b190d965229de7af925229d4f8eab600dc83', 'content/industrial495/data/assembly.json': '4849a67a17e85c438d789e463c17b6dd2a3dcf89d9e8984a4f48e998a3db7f67', 'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerstationinterior.cpp': '9a6aa0163217c5aee47af7efbf0d71635de0cea2bd096ecc13961cc60a11bd02'}
    if path in signs502 and (LAB/str(name)).is_file() and digest(LAB/str(name))==signs502[path]: return 'visual'
    equipment504={'content/industrial495/props/sm_w06i_prop_partsrack.uasset': '66ddd41f5648b8033460c1ada3385bf7a09182815d6bade673167dcef9b1246f', 'content/industrial495/props/sm_w06i_prop_powercabinet.uasset': '23111a326e59087bf55e63031c89f0b541d84b1040d858b99c388d5067cb099c', 'content/industrial495/data/assembly.json': 'c2d3771999b96a99c4f67ffca223b5949c22cc4a152d8dc378e20091a05f7cad'}
    if path in equipment504 and (LAB/str(name)).is_file() and digest(LAB/str(name))==equipment504[path]: return 'visual'
    # MAIN510: three NoCollision detail meshes and path-only C03 binding, exact reviewed bytes.
    detail510={'content/wayfarer/inspection509/c03coldchain/meshes/sm_c03_cooling_a.uasset': 'e757aec67f47ce91d41714ab765332e0475b611c2c2c7a1f1faec241d1c252f5', 'content/wayfarer/inspection509/c03coldchain/meshes/sm_c03_cooling_b.uasset': '4225225c0b38b1a603f61744e638f892a48bf153e3f07e48680a089a7e45d0c5', 'content/wayfarer/inspection509/c03coldchain/meshes/sm_c03_interior.uasset': '50820ad3b9c0f5bfc2eb64f98989e31e054fa299adf53b52a6961f26f00fc100', 'content/vessels/c03/bindings.json': 'a879fda73bbb6b016326d6db4160917eb75eb6511026a956d8fcc5e6c099b59a'}
    if path in detail510 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==detail510[path]: return 'visual'
    # MAIN511: one reviewed NoCollision cockpit mesh and path-only binding.
    detail511={'content/wayfarer/inspection511/c03cockpit/meshes/sm_c03_interior.uasset': 'd1c2eac1c2013cd828809493c4af35bb92da73659d5cfc83a2990939046cc73f', 'content/vessels/c03/bindings.json': '9229ee629190deb451f44b28186e66a3b6ae7634852d03e8f9dcf9842a4faee3'}
    if path in detail511 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==detail511[path]: return 'visual'
    # MAIN512: one reviewed NoCollision Hull and a path-only C03 binding.
    detail512={'content/wayfarer/inspection512/c03hull/meshes/sm_c03_hull.uasset': '70511fe7aead40aac4e2013fcba64fec1ad4b2dfbf67e9f34f16c8f84193f842', 'content/vessels/c03/bindings.json': '1ca2b1aea5e89711d1c3c08831583fba9b53a0e20c2da6f6f3ed14b9d39973c2'}
    if path in detail512 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==detail512[path]: return 'visual'
    # MAIN513: four reviewed NoCollision meshes, path-only bindings; rigid-sweep containment proved.
    detail513={'content/wayfarer/inspection513/c03boarding/meshes/sm_c03_cargolift_platform.uasset': '3122dd3267b1395c3132cc14d30b5131c90ac2ff7964d916133bf13a49769283', 'content/wayfarer/inspection513/c03boarding/meshes/sm_c03_cargolift_rampaft.uasset': '4bdd1ca4051869480bcfaf448561386aa2fce63b973e9b3f661c30db9b383343', 'content/wayfarer/inspection513/c03boarding/meshes/sm_c03_cargolift_rampfore.uasset': 'f5f8bb3a73ccfb0a2a7f68ff8d72236ff2f16626b30f7c74dc0f1ac3be928460', 'content/wayfarer/inspection513/c03boarding/meshes/sm_c03_cargolift_rampground.uasset': '455b8a115ecc6f2977b2a09faef7da815a5954cb39f24ce9effc6d4d2d2617d1', 'content/vessels/c03/bindings.json': 'f8618f9e701102616d3125d982e6e30cb8ba0cab442760fc989c7f158b28aec9'}
    if path in detail513 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==detail513[path]: return 'visual'
    # MAIN514 exact private texture/material copies; no geometric or collision edits.
    surface514={'content/wayfarer/inspection514/exterior/materials/mi_c03_exterior514_mat_0000.uasset': 'bf796e09f51be801f5f7c2a4bd5fe56df13e69c7ca84b589dbb2aedd2593dd2f', 'content/wayfarer/inspection514/exterior/materials/mi_c03_exterior514_mat_0003.uasset': '682008ff0fa68921616abf05a9c2a7ccc3ea5ba3edb3b069885f5d75414081b3', 'content/wayfarer/inspection514/exterior/materials/mi_c03_exterior514_mat_0004.uasset': 'b404cbbe1197a9560e45cf904014687d763f2b82a28350b6cb07b9ed7b94c32f', 'content/wayfarer/inspection514/exterior/materials/mi_c03_exterior514_mat_0028.uasset': '50fc7b8fa8a7625cdf44dea5081602439ed96522276a5abd78226ce6ab0c6d0f', 'content/wayfarer/inspection514/exterior/meshes/sm_c03_cargodoor_aft.uasset': '7292464aea975929bd030b2bd81083b076201c246cc9ba9e1d786326942759a7', 'content/wayfarer/inspection514/exterior/meshes/sm_c03_cargodoor_fore.uasset': '427cdf16413c2d03282aeab2e03f3f9b5ba358ce9da1e6360e21e6987662e74d', 'content/wayfarer/inspection514/exterior/meshes/sm_c03_hull.uasset': 'ea0aa5a48aee1622090488c992959c99d16988427eeb2a26b29072d5e95cb92c', 'content/wayfarer/inspection514/exterior/textures/t_c03_exterior514_bc.uasset': '65eb31835c53eab7c7ab934c4d5a601a732a0c6c24db8e8326db82dc7c411c6d', 'content/wayfarer/inspection514/exterior/textures/t_c03_exterior514_orm.uasset': '5cac9cfccdd9e103a4fa2e411a921cd855e67b65188f33818bae6fd6ae6e7f34', 'content/vessels/c03/bindings.json': '0aeaa1eefadb5f4fcbcc36dbdc1d99863c17df8bd7e05671e75e72e7175a9939'}
    if path in surface514 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==surface514[path]: return 'visual'
    # MAIN515 exact private Deck material copy; P20 and geometry unchanged.
    surface515={'content/wayfarer/inspection514/deck/materials/mi_c03_deck514_mat_0000.uasset': '07b9ff2d7bff085ef11973ad3b72e8a902c6808653193dd05a12a240054ec93c', 'content/wayfarer/inspection514/deck/meshes/sm_c03_deck.uasset': '4d44606e05696c562778410d348ba90e39eb798a2dfc13912754c0b4188b446b', 'content/wayfarer/inspection514/deck/textures/t_c03_deck514_bc.uasset': '2cfccfab175844e30bcd175d0581a9c79747464e216001f86837661795ea81e5', 'content/wayfarer/inspection514/deck/textures/t_c03_deck514_orm.uasset': 'cfbe538832f80a827a3a2f4c05ed4af35111d736def151166777d73d49bbf277', 'content/vessels/c03/bindings.json': '11743797ebfe2b94743c01a52df6cbe51621b8142bfb8e8585c1c0ea9e2695c6'}
    if path in surface515 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==surface515[path]: return 'visual'
    # MAIN517: native geometry/normals identical, private cockpit UV0 + BC/ORM only.
    cockpit517={'content/wayfarer/inspection517/c03cockpit/materials/mi_c03_cockpit517_mat_0028.uasset': '9677240baece41b10bebc3fd06b8cb7a4d325988d25414bda345490002c51577', 'content/wayfarer/inspection517/c03cockpit/meshes/sm_c03_interior.uasset': '3ab7358e4af0b4fff711c537f6989dbbd7fef676b18c43d04c3ebf2fa919e94e', 'content/wayfarer/inspection517/c03cockpit/textures/t_c03_cockpit517_bc.uasset': '641b403176898d8b1087daf9d8059658642a46b989e9757daeb8b53a20980afe', 'content/wayfarer/inspection517/c03cockpit/textures/t_c03_cockpit517_orm.uasset': 'd6fbdc6cf0a82270f9375ed2cb982e5272c67ef34ea868f3810ba801932e490b', 'content/vessels/c03/bindings.json': '3b4b5c4c5fa9b9538596e1695431ba8d607cbed50ad7dd1a537099b48ecaa303'}
    if path in cockpit517 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==cockpit517[path]: return 'visual'
    # MAIN519: exact additive closure; native NoCollision, clear protected geometry, unreachable beyond console.
    closure519={'content/wayfarer/inspection519/c03closure/meshes/sm_c03_cockpitclosure.uasset': '23aee618bbb1f50a1617b9d7d0a880531ec9bc003b2f0da42d3914cc18332314', 'content/vessels/c03/bindings.json': '48afb1f503e4e458144a9bb5fff9475ff7d0de31ae2b1d86633b72062e73fa8f'}
    if path in closure519 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==closure519[path]: return 'visual'
    # MAIN522: exact private closure replacement, no collision/other scene changes.
    joints522={'content/wayfarer/inspection522/c03joints/meshes/sm_c03_cockpitclosure.uasset': '9bd03c5c88573eb61eea48de46d962848d88014feb1687854fd627d8df56be15', 'content/vessels/c03/bindings.json': '690504487bc7bcda506f3266a7e45c54c48463e5fd2045abcf343d3218806b91'}
    if path in joints522 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==joints522[path]: return 'visual'
    # MAIN524: measured service pose applied to existing C03 replace job.
    pump524={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerengineerpawn.cpp': '95500393ce94b0fe77f923be76cd597b27d3b1fa38536da33e9a261c70fcfba1', 'plugins/wayfarerruntime/source/wayfarerruntime/public/wayfarerengineerpawn.h': '7cfdd50a266e3ad6873b8b672947a363433050aa408cd12a40579ab2f9e9caec'}
    if path in pump524 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==pump524[path]: return 'visual'
    # MAIN526: optional per-light dimensions; exact calibrated C03 lights-only JSON.
    cabin526={'plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarervesselinterior.cpp': '8bd1cd84ba58b7a9b92ad165af1936a0db5ebb17476b48f875e515da6483a119', 'content/vessels/c03/bindings.json': 'b02b891cc3f8088cf47062a42cf10138c1bb91fc67f2dda3e01760e0e40bf1f2'}
    if path in cabin526 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==cabin526[path]: return 'visual'
    # MAIN529: two native-reviewed NoCollision liners; every old scene row unchanged.
    liners529={'content/wayfarer/inspection527/c03forwardliner/meshes/sm_c03_forwardliner.uasset': 'ae72d8c8740949196dd128ca7e4176596dd3355233036a377f589d565d13dd77', 'content/wayfarer/inspection527/c03starboardliner/meshes/sm_c03_starboardliner.uasset': 'f8ce009854b8825fa89e21bc803946ceda0ab4d4c24582e1b09589201558b10c', 'content/vessels/c03/bindings.json': 'e44cdac6fc79f339889a1902f17bb627255c9d26522362b4784216851c533941'}
    if path in liners529 and (LAB/str(name).replace('\\','/')).is_file() and digest(LAB/str(name).replace('\\','/'))==liners529[path]: return 'visual'
    if '/config/' in '/'+path: return 'core'
    if '/docs/' in '/'+path: return 'docs'
    if base.endswith(('.md','.txt')): return 'docs'
    if '/tools/' in '/'+path: return 'workflow'
    if any(k in base for k in ('audit','regression','commandlet','capture')): return 'audit'
    if any(k in base for k in ('savestore','domain','gameruntime','playercontroller','.build.cs')):
        return 'core'
    # UI19 owns local selection and drawing only; existing navigation transactions are unchanged.
    if base in {'wayfarernavigationmap.h','wayfarernavigationmap.cpp','wayfarernavigationmap580.inl','wayfarernavigation580.inl'}: return 'ui'
    if base in {'wayfarerstarmap581.inl','wayfarerpublicrelease.h'}: return 'ui'
    if 'clienthud' in base: return 'shared-ui'
    if any(k in base for k in ('hud','interfacecopy','copy-table','instrument','repairui','encounterui','workbench','benchmotion','title316','practicepresentation')):
        return 'ui'
    if any(k in base for k in ('econom','trade','settlement','contract','ledger','cargo.cpp','cargo.h','repair.cpp','repair.h','engineer.cpp','business.cpp')):
        return 'transaction'
    # MAIN479: this exact renderer owns only GP008 components/material parameters.
    if base == 'wayfarerdriveplumes330.inl': return 'visual'
    if any(k in base for k in ('flightvisual','material','lighting','presentation')): return 'visual'
    if any(k in base for k in ('flight','dock','pilot','camera','collision','approach','mechanism','pursuit')): return 'navigation'
    if base.endswith('.uasset') and base.startswith(('mi_','m_','t_')): return 'visual'
    # MAIN411 reviewed visual-only copies: no collision, actors, animation or scripts.
    # Keep this exact allowlist small; unknown binary assets still require full review.
    if path in {'content/exterior408/meshes/batch_013_part_02484.uasset',
                'content/exterior408/meshes/batch_013_part_02487.uasset',
                'content/exterior408/meshes/batch_013_part_02478.uasset',
                'content/exterior412/meshes/batch_013_part_02488.uasset',
                'content/exterior412/meshes/batch_013_part_02479.uasset',
                'content/exterior417/meshes/batch_013_part_02484.uasset'}: return 'visual'
    if base.endswith('.uasset') and base.startswith(('sm_','sk_')): return 'navigation'
    if Path(base).suffix in ('.fbx','.png','.usf','.ush','.svg'): return 'visual'
    # Binary Unreal assets can contain collision, scripts or world placement.
    return 'core'

def select(paths, publish=False, test_only=False, *, impacts=(), milestone=False, surfaces=1):
    if not paths: raise ValueError('Supply all changed paths')
    if publish and test_only: raise ValueError('QA builds cannot be published')
    if not 1 <= surfaces <= 4: raise ValueError('Group into 1..4 representative layout families')
    if set(impacts)-set(IMPACTS): raise ValueError('Unknown impact')
    kinds = {classify(p) for p in paths} | set(impacts)
    if any('tools/ui297/' in p.replace('\\','/').lower() for p in paths): kinds.add('audit')
    full = milestone or 'core' in kinds
    game = full or bool(kinds-{'docs','workflow'})
    visual = full or bool(kinds & {'ui','shared-ui','visual','navigation'})
    checks = {}
    if 'workflow' in kinds: checks['workflow-tests']='cpu'
    if 'audit' in kinds: checks['audit-negative']='cpu'
    if game: checks['full-native' if full else 'focused-native']='cpu'
    if visual:
        checks.update({'affected-client-720':'client','affected-client-1080':'client'})
    if publish or 'shared-ui' in kinds: checks['normal-entry']='client'
    if full or 'transaction' in kinds: checks['transaction-recovery']='client'
    if full or 'navigation' in kinds: checks['flight-handoff']='client'
    if full: checks['cross-process-freight']='client'
    selected=set()
    if kinds & {'ui','shared-ui'}: selected.add('copy-layout')
    if game: selected.update(('rules','native-map'))
    if visual: selected.add('render')
    if full: selected.add('cross-process-freight')
    if publish: selected.add('release-binary')
    # Running / paused / result per layout family; other assertions need no screenshot.
    budget=3*surfaces if visual else (1 if publish else 0)
    return dict(policy=POLICY,impacts=sorted(kinds),fullRegression=full,gameBuildRequired=game,
        requiredChecks=checks,suites=[s for s in SUITES if s in selected],
        captureBudget={'720':budget,'1080':budget},
        stopRule='All required checks complete: stop. Rerun only changed dependencies or a diagnosed failure.')

def suites(paths,publish=False,test_only=False):
    return select(paths,publish,test_only)['suites']

def stability_commands(paths,publish=False):
    # VerifyClient already includes UI297/current. Never ask for both.
    kinds={classify(p) for p in paths}
    if 'core' in kinds: return ['Tools/Run-Headless.ps1 -Task VerifyClient']
    if any('presentationregression' in p.lower() or 'ui297/' in p.replace('\\','/').lower() for p in paths):
        return ['python Tools/UI297/verify.py negative']
    return []

def source_hashes(root=LAB):
    return {p.relative_to(root/SOURCE).as_posix():digest(safe(p,root))
        for p in sorted((root/SOURCE).rglob('*')) if p.is_file()}

def project_path(name,root=LAB):
    p=Path(name); return safe(p if p.is_absolute() else root/p,root)

def create(paths, *, task, publish=False, test_only=False, impacts=(), milestone=False,
           surfaces=1, baseline=None, scope_review='',root=LAB, baseline_runtime=False, baseline_sources=None):
    normalized=[project_path(n,root).relative_to(root).as_posix() for n in paths]
    result=select(normalized,publish,test_only,impacts=impacts,milestone=milestone,surfaces=surfaces)
    current=source_hashes(root)
    previous=load(project_path(baseline,root)) if baseline else {}
    old=previous.get('sourceHashes',{})
    if baseline_sources:
        if baseline_runtime or not (publish and previous.get('passed') and previous.get('testOnly') is False):
            raise ValueError('Pinned sources require a verified normal baseline')
        for name,archive in baseline_sources.items():
            p=project_path(archive,root)
            archived_header = Path(name).parent.as_posix() in {'WayfarerRuntime/Private','WayfarerRuntime/Public'} and Path(name).suffix=='.h'
            if ((name not in current and not archived_header) or name not in old or not p.is_relative_to(root/'Automation/Evidence')
                    or not p.as_posix().endswith('/'+name) or digest(p)!=old[name]
                    or (SOURCE/name).as_posix() in normalized):
                raise ValueError('Unverified baseline source: '+name)
            current[name]=old[name]
    if baseline_runtime:
        if not (publish and previous.get('passed') and previous.get('testOnly') is False and old):
            raise ValueError('Content-only packaging requires an accepted ordinary program')
        lettering={'MAIN726':CABINET_LETTERING_726,'MAIN727':CIRCUIT_727,'MAIN728':SILL_728,'MAIN730':FRAMES_730,'MAIN731':HEADER_731,'MAIN738':PUMP_738,'MAIN742':PUMP_742,'MAIN748':EXTERIOR_748,'MAIN752':COWL_752,'MAIN755':CURTAIN_755,'MAIN758':PILOT_SEAT_758,'MAIN760':CABIN_LOCKERS_760}.get(task,{})
        reviewed_lettering={n for n in normalized if n.startswith('Content/')}==lettering.keys() and all(digest(root/n)==v for n,v in lettering.items())
        if task=='MAIN786':
            bedding = {p.relative_to(root).as_posix():h for p,h in bedding_art_786(root)[0].values()}
            if (previous.get('version')!=782 or {n for n in normalized if not n.startswith('Tools/')}!=bedding.keys()
                    or not all(digest(root/n)==h for n,h in bedding.items())):
                raise ValueError('The bedding release requires the final mattress, pillow and blanket on MAIN782')
            lettering, reviewed_lettering = bedding, True
        if task in ('MAIN808','MAIN809','MAIN822','MAIN826'):
            selection, required_base, base_version, observer = {
                'MAIN808': (BERTH_SELECTION_808, 'K01Bedding786', 786, 'berth-wall-observer'),
                'MAIN809': (GALLEY_SELECTION_809, 'K01Berth808', 808, 'galley-observer'),
                'MAIN822': (TABLET_SELECTION_822, 'VesselSwitch821', 821, 'tablet-observer'),
                'MAIN826': (BREAKFAST_SELECTION_826, 'K01DutyTablet822', 822, 'breakfast-observer'),
            }[task]
            if (project_path(baseline, root) != root/'Automation/Evidence'/required_base/'normal/static.json'
                    or previous.get('version') != base_version
                    or {n for n in normalized if not n.startswith('Tools/')} != {selection}):
                raise ValueError(f'{task} requires its reviewed cabin selection over MAIN{base_version}')
            lettering, reviewed_lettering = {selection}, True
            for height in (720, 1080):
                result['requiredChecks'][f'affected-client-{height}'] = observer
            if task in ('MAIN822','MAIN826'):
                # Both selections were approved on photographed full-HD views.
                del result['requiredChecks']['affected-client-720']
                result['captureBudget']={'720':0,'1080':2 if task=='MAIN822' else 1}
        if any(not n.startswith('Tools/') and not (reviewed_lettering and n in lettering) and not (n.startswith('Content/') and n.endswith('.uasset')
               and Path(n).name.startswith(('MI_','M_','T_'))) for n in normalized):
            raise ValueError('Content-only packaging accepts materials, textures and their workflow only')
        executable=project_path(previous['exe'],root)
        relative=executable.relative_to(project_path(previous['root'],root)).as_posix()
        if digest(executable)!=previous['hashes'][relative]: raise ValueError('Baseline executable changed')
        current=old
        if task=='MAIN730' and (not reviewed_lettering or previous.get('version')!=729):
            raise ValueError('E2 requires all four reviewed fixed frames over MAIN729')
        if task=='MAIN731' and (not reviewed_lettering or previous.get('version')!=730):
            raise ValueError('The lintel release requires only the reviewed maintenance frame over MAIN730')
        if task=='MAIN738' and (not reviewed_lettering or previous.get('version')!=737):
            raise ValueError('The C-02 revision requires the reviewed cartridge and saddle over MAIN737')
        if task=='MAIN742' and (not reviewed_lettering or previous.get('version')!=741):
            raise ValueError('B2 requires the reviewed two flanges and twelve fasteners over MAIN741')
        if task=='MAIN748' and (not reviewed_lettering or previous.get('version')!=747):
            raise ValueError('The exterior release requires the eleven reviewed meshes over MAIN747')
        if task=='MAIN752' and (not reviewed_lettering or previous.get('version')!=748):
            raise ValueError('The C-03 nose release requires the reviewed hull and its private satin material over MAIN748')
        if task=='MAIN755' and (not reviewed_lettering or previous.get('version')!=754):
            raise ValueError('The K-01 curtain requires the approved cloth, web and fabric on MAIN754')
        if task=='MAIN760':
            if not reviewed_lettering or previous.get('version')!=758:
                raise ValueError('The K-01 cabinet rollout requires its 22 photographed assets over MAIN758')
            for height in (720,1080):
                result['requiredChecks'][f'affected-client-{height}']='cabin-fronts-observer'
        if task=='MAIN758':
            if not reviewed_lettering or previous.get('version')!=755:
                raise ValueError('The final B2 seat requires both reviewed meshes and three fabric assets on MAIN755')
            for height in (720,1080):
                result['requiredChecks'][f'affected-client-{height}']='pilot-seat-observer'
        if task=='MAIN755':
            for height in (720,1080):
                result['requiredChecks'][f'affected-client-{height}']='curtain-observer'
        if task=='MAIN728':
            if not reviewed_lettering or previous.get('version')!=727:
                raise ValueError('Sill promotion requires all ten reviewed assets on MAIN727')
            # The player accepted exactly two existing 720p poses and requested reuse.
            del result['requiredChecks']['affected-client-1080']
            result['requiredChecks']['affected-client-720']='sill-observer'
    delta=[(SOURCE/n).as_posix() for n in sorted(set(old)|set(current)) if old.get(n)!=current.get(n)] if baseline else []
    stability_paths=normalized
    if task in ('MAIN1011','MAIN1012') and publish:
        from importlib import import_module
        policy='cockpit1011_final' if task=='MAIN1012' or 'Automation/Evidence/K01HelmIntegration/craft-r19/assembly.json' in normalized else 'cockpit1011'
        cockpit=import_module(f'{__package__}.{policy}' if __package__ else policy)
        if policy=='cockpit1011_final':
            cockpit.select_revision(next(r for r in ('r22','r21','r20','r19') if f'Automation/Evidence/K01HelmIntegration/craft-{r}/assembly.json' in normalized))
        base_version=1011 if task=='MAIN1012' else 1010
        if (project_path(baseline,root)!=root/cockpit.BASE/'static.json' or previous.get('version')!=base_version
                or baseline_sources or baseline_runtime or test_only or impacts or milestone or surfaces!=4
                or set(normalized)!=set(cockpit.files(root))):
            raise ValueError('R18 requires the installed R17 production client and the authored cockpit change list')
        current,delta=old,[]
        stability_paths=cockpit.RULES
        result=select(stability_paths,publish=True,impacts=('visual',),surfaces=surfaces)
    if task=='MAIN1025' and publish:
        from importlib import import_module
        cockpit=import_module(f'{__package__}.cockpit1025' if __package__ else 'cockpit1025')
        if (project_path(baseline,root)!=root/cockpit.BASE/'static.json' or previous.get('version')!=1012
                or baseline_sources or baseline_runtime or test_only or impacts or milestone or surfaces!=4
                or set(normalized)!=set(cockpit.files(root))):
            raise ValueError('MAIN1025 requires the installed R22 production client and the R34 native cockpit round')
        current,delta=old,[]
        stability_paths=cockpit.RULES
        result=select(stability_paths,publish=True,impacts=('visual',),surfaces=surfaces)
    if task=='MAIN1010' and publish:
        from importlib import import_module
        repair=import_module(f'{__package__}.cockpit1010' if __package__ else 'cockpit1010')
        revision=next((n for n in ('r17','r16','r15') if (repair.ART/('craft-'+n)/'assembly.json').as_posix() in normalized),'r14')
        if (project_path(baseline,root)!=root/repair.BASE/'static.json' or previous.get('version')!=1009
                or baseline_sources or baseline_runtime or test_only or impacts or milestone or surfaces!=4
                or set(normalized)!=set(repair.files(root,revision))):
            raise ValueError('The cockpit repairs require the installed 1009 client and the matching two native increments')
        current=old
        delta=[]
        stability_paths=repair.RULES
        result=select(stability_paths,publish=True,impacts=('visual',),surfaces=4)
    if task=='MAIN1009' and publish:
        from importlib import import_module
        merged=import_module(f'{__package__}.integrated1009' if __package__ else 'integrated1009')
        if project_path(baseline,root)!=root/merged.BASE/'static.json' or baseline_sources or baseline_runtime or test_only or impacts or milestone or surfaces!=4:
            raise ValueError('1009 requires the ordinary 1008 source and program baseline')
        current,delta=merged.inputs(root)
        if set(normalized)!={merged.SELECTION,*[p.as_posix() for p in merged.FIXED],*delta,*merged.RULES}:
            raise ValueError('Unexpected selected source, content or release policy')
        stability_paths=merged.RULES
        result=select(stability_paths,publish=True,impacts=('visual','navigation','transaction','shared-ui'),surfaces=surfaces)
        result['requiredChecks'].update({'normal-entry':'integrated-entry','transaction-recovery':'integrated-freight'})
    if task=='MAIN1008' and publish:
        from importlib import import_module
        helm=import_module(f'{__package__}.helm1008' if __package__ else 'helm1008')
        if (project_path(baseline,root)!=root/helm.BASE/'static.json' or previous.get('version')!=1002
                or baseline_sources or baseline_runtime or test_only or impacts or milestone or surfaces!=1):
            raise ValueError('K-01 requires the ordinary MAIN1002 baseline and its full selected production source tree')
        current,delta=helm.selected_sources(root)
        if set(normalized)!={helm.SELECTION,helm.EFFECTIVE,*delta,*helm.TOOLS} or len(set(normalized))!=len(normalized):
            raise ValueError('Expected the exact reviewed K-01 source delta and release workflow')
        stability_paths=[helm.SELECTION,*helm.TOOLS]
        result=select(stability_paths,publish=True,impacts=('visual','navigation'))
    if task=='MAIN1000' and publish:
        from importlib import import_module
        exterior=import_module(f'{__package__}.exterior1000' if __package__ else 'exterior1000')
        selected=load(root/exterior.SELECTION)
        if (project_path(baseline,root)!=root/exterior.BASE/'static.json' or previous.get('version')!=826
                or baseline_sources or baseline_runtime or selected['bundleSHA256']!=exterior.BUNDLE
                or selected['performancePatchSHA256']!=exterior.PATCH_SHA or selected['psoSHA256']!=exterior.PSO_SHA):
            raise ValueError('MAIN1000 baseline or reviewed selection changed')
        for key,rel in selected['sourcePaths'].items():
            path=project_path(rel,root)
            if not path.is_relative_to(root/'Automation/Evidence') or not path.as_posix().endswith('/'+key):
                raise ValueError('Unexpected production source archive '+rel)
            current[key]=digest(path)
        if current!=selected['sourceHashes'] or any(old[n]!=current[n] for n in old if Path(n).name in exterior.AUDIT):
            raise ValueError('Ordinary source selection mismatch')
        delta=[selected['sourcePaths'][n] for n in sorted(current) if old.get(n)!=current[n]]
        if {n for n in normalized if not n.startswith('Tools/')}!={exterior.SELECTION,*delta}:
            raise ValueError('MAIN1000 must contain exactly the selected production sources')
        result=select([exterior.SELECTION,*[n for n in normalized if n.startswith('Tools/')]],publish=True,
                      impacts=('visual','navigation','transaction'),surfaces=surfaces)
    if task=='MAIN821' and publish:
        from importlib import import_module
        release = import_module(f'{__package__}.k01_backlog821' if __package__ else 'k01_backlog821')
        owner = (SOURCE/release.OWNER).as_posix()
        if (previous.get('version')!=820 or set(delta)!={owner} or baseline_runtime or
            old.get(release.OWNER)!=release.OLD or current.get(release.OWNER)!=release.NEW or
            {n for n in normalized if not n.startswith('Tools/')}!={owner,BACKLOG_SELECTION_821} or
            digest(root/BACKLOG_SELECTION_821)!=release.SELECTION_SHA):
            raise ValueError('MAIN821 requires the reviewed C-03 collision grouping and K-01 doors/inspection covers over MAIN820')
        result=select([BACKLOG_SELECTION_821,*[n for n in normalized if n.startswith('Tools/')]],publish=True,surfaces=2)
        # Hull contact is evaluated in the physics scene. The same ordinary ship session
        # verifies startup and the five affected states; the historical K-01 pictures are pinned by the selection.
        del result['requiredChecks']['affected-client-1080']
        result['captureBudget']={'720':5,'1080':0}
    if task=='MAIN820' and publish:
        from importlib import import_module
        proof=import_module(f'{__package__}.dining820_evidence' if __package__ else 'dining820_evidence')
        files=proof.gameplay_sources(root)
        expected={(SOURCE/name).as_posix() for name in files}
        if (baseline_runtime or previous.get('version')!=809 or set(delta)!=expected
                or {n for n in normalized if not n.startswith('Tools/')}!=expected|{DINING_SELECTION_820}
                or any(current.get(n)!=sha for n,sha in files.items())):
            raise ValueError('MAIN820 requires the six photographed transient interactions and the dining selection over MAIN809')
        # The exact game diff is presentation and local E targeting only. No
        # transactions, navigation, campaign fields or audit code were changed.
        result=select([DINING_SELECTION_820,*[n for n in normalized if n.startswith('Tools/')]],
                      publish=True,impacts=('ui',),surfaces=2)
        for height in (720,1080):
            result['requiredChecks'][f'affected-client-{height}']='dining-observer'
    if task=='MAIN754' and publish:
        expected={(SOURCE/n).as_posix() for n in DISPATCH_754}
        if (previous.get('version')!=752 or set(delta)!=expected or set(normalized)!=expected
                or any(old[n]!=DISPATCH_729[n] or current[n]!=sha for n,sha in DISPATCH_754.items())):
            raise ValueError('MAIN754 requires the two reviewed dispatch 46 sources on MAIN752')
        result['requiredChecks']['affected-client-720']='client'
        result['captureBudget']={'720':2,'1080':0}
    if task=='MAIN729' and publish:
        expected={(SOURCE/n).as_posix() for n in DISPATCH_729}
        if (previous.get('version')!=728 or set(delta)!=expected or set(normalized)!=expected
                or any(current[n]!=sha for n,sha in DISPATCH_729.items())):
            raise ValueError('MAIN729 is limited to the two reviewed robot-ground sources over MAIN728')
        result['requiredChecks']['affected-client-720']='sill-observer'
        result['captureBudget']={'720':2,'1080':0}
    if publish:
        if not baseline or not old or not scope_review.strip(): raise ValueError('Release needs prior source receipt and scope review (assets/config/dependencies included)')
        if set(delta)-set(normalized): raise ValueError('Unlisted source changes: '+str(sorted(set(delta)-set(normalized))))
        if not result['gameBuildRequired']: raise ValueError('Docs/tool-only changes do not create a new game release')
    for n in normalized:
        if not (root/n).is_file() and not (n in delta and n.removeprefix(SOURCE.as_posix()+'/') in old):
            raise ValueError('Missing input, not a verified deletion: '+n)
    result.update(task=task,release=publish,testOnly=test_only,paths=normalized,
        options=dict(impacts=list(impacts),milestone=milestone,surfaces=surfaces),
        inputs={n:digest(root/n) if (root/n).is_file() else None for n in normalized},sourceHashes=current,
        configHashes={p.relative_to(root).as_posix():digest(safe(p,root)) for p in sorted((root/'Config').rglob('*')) if p.is_file()},
        sourceDelta=delta,scopeReview=scope_review,
        baseline={'path':project_path(baseline,root).relative_to(root).as_posix(),'sha256':digest(project_path(baseline,root))} if baseline else None,
        stabilityCommands=stability_commands(stability_paths,publish))
    if baseline_runtime:
        result['options']['baseline_runtime']=True
    if baseline_sources:
        result['options']['baseline_sources']=baseline_sources
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('paths',nargs='+')
    a.add_argument('--task',required=True);a.add_argument('--release',action='store_true');a.add_argument('--test-only',action='store_true')
    a.add_argument('--impact',action='append',choices=IMPACTS,default=[]);a.add_argument('--milestone',action='store_true')
    a.add_argument('--surfaces',type=int,default=1);a.add_argument('--baseline');a.add_argument('--scope-review',default='')
    a.add_argument('--output',type=Path,default=OUT/'current-test-plan.json');o=a.parse_args()
    p=create(o.paths,task=o.task,publish=o.release,test_only=o.test_only,impacts=o.impact,
        milestone=o.milestone,surfaces=o.surfaces,baseline=o.baseline,scope_review=o.scope_review)
    write(project_path(o.output),p)
    print(json.dumps({k:p[k] for k in ('task','impacts','requiredChecks','captureBudget')},ensure_ascii=False))

if __name__=='__main__': main()
