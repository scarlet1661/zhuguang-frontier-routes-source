"""Build a native patch on a verified immutable UE 5.9 distribution.

This cannot create or certify an editor kit or a new content cook. Neither
old directories in %TEMP% nor a locally edited selection are authority here.
"""
from pathlib import Path
import sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime59 import (EXE, OUT, REL, acceptance_session, materialize, location,
                       inventory, certified, resources, reserve, TemporaryDirectory,
                       digest, load, store, require, proven)
import author59, edition, package_map59

BASE='crossing299'
COOK='crossing192'
LOCK={
    'ue59/crossing299-staged.json':'e3bd2f5261ff8a2b235de3f201a2427303298cd26fbcd97613fa15305b9a2060',
    'ue59/crossing192-staged.json':'05d5295c31395896f769a92a158b01301c285c66cfe39109cd4f21fe96eda566',
    'ue59/recipes.json':'1f0864ebe49bdd6d7fde36e8425cffeab8f4f0a84d05f642fe20234b14f33a6f',
    'crossing299-play/installed.json':'60e5b7b15f6853a660b7b48c8d01ba13752cfbc2e7268386aa2f6253095752da',
    'crossing299-play/startup.json':'2438b026b1207687790b6369fd355e896bd1be1dfd7c2b0df27c79b98ded9057',
}
# Reviewed generated private modules. No new UHT types, assets or headers.
DELTA={'crossing300':{
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'283c82d1c329941a5b1d637c3d4b5c1f035597435d6e0ade79479e41f58f1f66',
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'672aed32f88e28a7a1740d2b1f6ac7fac72887e49559dffb88af7f0a034213ce'}}
# A purely visual change in the same runtime translation unit. Only
# receding hull meshes are staggered, without changing content or gameplay.
DELTA['crossing301']={**DELTA['crossing300'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'d23cffebfa91b82bdf509373e710f915d39ae2ecb0f4351e82d851a4139c23fe'}

# 302 adds per-view input preferences and the title/pause controls.
DELTA['crossing302']={**DELTA['crossing301'],
'WayfarerRuntime/Private/WayfarerCharacter.cpp':'9a707fdfc671bbfc023013c0d03a34799218d2c8cde2c2a71c48bbfdf8428f15',
'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'1e925959f5ad5ac2238fc01342552c2493450cc1270c731ec20d280d2e9b5b6d'}

# 303 only replaces the slider brush and pause-menu height.
DELTA['crossing303']={**DELTA['crossing302'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'82381c99576ac322d118543ff9ddbc1865e7b55e05a348afb1e1330c004684fd'}

# 304 adds the S100 workstand, switch interaction and its matching range.
DELTA['crossing304']={**DELTA['crossing303'],
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'a6c3ec3cb3035f3db9cd9ce143ffd22df4c018587dd3ef6fd316295a72ef7ee0',
    'WayfarerRuntime/Private/WayfarerInteraction.cpp':'50ea6cd6f57c757ca57233455de9b8adb6d3a12f5f22cad3be8be168a602d90b',
    'WayfarerRuntime/Private/WayfarerKestrelHelm.cpp':'4aa76409a418c2873ae4e5d9d578c7b76dfd9a343649a23f245d8fdfcbabe959'}

# Two existing, private, text-only HUD includes. Pin both complete contents
# and their actual include sites. Older versions remain cpp-only.
HUD305={
    'WayfarerRuntime/Private/WayfarerNavigation580.inl':'97c219ede4aed0c8f118841d0d8d868dccb1da60f039a36be1aa2c6a20520127',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'78edc0850448c00526f412ab94b6efb6f54a7201dcb3de8927c3c3e48dfcfbb9'}
DELTA['crossing305']={**DELTA['crossing304'],**HUD305}
DELTA['crossing306']={**DELTA['crossing305'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'59655244305920def67c9e2d815fa14d43486d85fd3641f73b4883d8cace3868',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'e48fdefae1b31d0122d259edb3b0fd83e6c0e94e689a9f84499b90d39aa7ece8'}
DELTA['crossing307']={**DELTA['crossing306'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'f2d4a31bb0b2b96bc009517096a064ca13132c43c92dc2243d85b02d8cf4cfe7'}
DELTA['crossing308']={**DELTA['crossing307'],
    'WayfarerRuntime/Private/WayfarerCargo.cpp':'d66456e3d80ca3ebf1b7c75c4fb15ae01f0f9aefffe0d04a2e5e105d560fd23e'}
DELTA['crossing309']={**DELTA['crossing308'],
    'WayfarerRuntime/Private/WayfarerCargo.cpp':'cb8fad6a772afee65ca6e093345f00324ed88bd14f191f07388b0ec12f729bf3'}
DELTA['crossing310']={**DELTA['crossing309'],
    'WayfarerRuntime/Private/WayfarerCargo.cpp':'2b4bab6f645c82ffb0fddea128f030237e0c703d1b4aba44174b1d155e27105d',
    'WayfarerRuntime/Private/WayfarerCargoPresentation.cpp':'96c25b1734e07ce51f8c4fb42361c776e1ee844ce3a2ea0bcf3c3d83a5273c8c',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'adb2298956613dc28253867f1d228409c43edac02b9ce2ab9fddebedd6b159be'}
DELTA['crossing311']={**DELTA['crossing310'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'256bd25e1328f6650d3c57ac0b742c94809d941ce622e54281af3186aa1b9fa4',
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'ca5209ccfafa7f9866d46e03243d56b8b4cefcb9639123beea470a553eed2f48'}
DELTA['crossing312']={**DELTA['crossing311'],
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'5db89dce4cef84b122c76be1c2fdd882f1e9a5a0646a980314a35967dabe2ee6'}
DELTA['crossing313']={**DELTA['crossing312'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'67463ddeef4760aaaa3ecf1026e805ff0496f5d61f2ef25905dff2d33fe71417',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'99c3e4cc828e4d3b8275efa3e6625a8a7273830c883b4dc1726fd8787621b6f8'}
DELTA['crossing314']={**DELTA['crossing310'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'59d6b76d9fb4516b9401fa7dcf7fdc1c52e374bef318fa0e57bcb3e228264965',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'9369df9af4f19d1968e7ba93cb22639dc352673506f71070641a0af79af0aa1f'}
DELTA['crossing315']={**DELTA['crossing314'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'5f859ddba36d1ff89d481af62f589f4ad2912c91234ff3ebfcfff4d88cb2c355'}
DELTA['crossing316']={**DELTA['crossing315'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'a5714099f5d0bd4db4e604e894c21b241f9bc517d9b76daada87fc60e8d27c5a',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'da06a8c67f11d537c4f7248be303089b2835dd2c7bcacb80a284047ac2357936'}
DELTA['crossing317']={**DELTA['crossing316'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'0b464c4784d2d7d909bf685cfa1a932b5bfd8a54dfcae1698693057868df040d'}
DELTA['crossing318']={**DELTA['crossing317'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'99397ce9955b5709a32edf00a38f46d70d285c8a2a53ebb3d1bd0509b0a33ac6'}
DELTA['crossing319']={**DELTA['crossing318'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'c81e506cc6a82f999bfad1d7d0676593f648a42a07a54b9c23848419ec6ea51c',
    'WayfarerRuntime/Private/WayfarerSaveStore.cpp':'d49548d19acc43fb4e183d2a80486edb3cef77b51aaa3baab666fdbce5cee25f'}
DELTA['crossing320']={**DELTA['crossing318'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'69894c3365849f7adcc0dbf075a293d38f93eb91bf0ef11994f3a1faa7102a0a',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'a545af9b0c9ca6ce6de14e09df6184f34316fe92593c3b69a90fa17448313776'}
DELTA['crossing321']={**DELTA['crossing320'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'43ce59343180512a9e99daaa88541358fb36c8fe5a617fffe42d06fd5090f469'}

DELTA['crossing322']={**DELTA['crossing321'],
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'704bc2cab4f2a548c250a5ebd5372d7d2f952949d3de8e44d2a8c12cf9eb51ac'}

DELTA['crossing323']={**DELTA['crossing322'],
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'021505ee3f5da325c18cf5607155ccabdbec42d4aeff9193e14578945d100126'}

DELTA['crossing324']={**DELTA['crossing323'],
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'428729cd22612d45fbef749e87e4647856b789c748332ac87adb31df38805b4b'}

DELTA['crossing325']={**DELTA['crossing324'],
    'WayfarerRuntime/Private/WayfarerSaveStore.cpp':'e3f1f62d18cb4ffa5d7ed359a8719e0119bec62985923a447bc252f32b94920d',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'d60b801762cd631bb9d01c434594fbbdba09d7ec6437a2e02bf83705f1948f4c'}

DELTA['crossing330']={**DELTA['crossing325'],
    'WayfarerRuntime/Private/WayfarerCharacter.cpp':'b83c52f16e825bf64d8e56f2bbe510f3aaa7eaad578a9bc7254920aa351aaa2a',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'426d773909f9286158f336da1928b636c8f8ac4f5b058772a1b4b23019dc455a',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'4b010a61f7e63d5d9e00025472442e5a9c8a1955d0b65a17de16aca3e1a2d33b',
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'e1a03b5c95dd777f90a9d08fecdb5b5922844fa352df59a43d103ea7caf23081'}

DELTA['crossing333']={**DELTA['crossing330'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'d878c30638eaef170a24adee4224636bf92c50d69a28d06e872e8d1a99901eb4',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'39392b3b2935154ef9cb4bbb15758b212033e3e5db0160798f2ee8e5c5b12300'}

DELTA['crossing334']={**DELTA['crossing333'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'c85eb14ce99f766f5f01c12e51447fc758e1e4add1f9e8d7e1f41e6686191299',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'460688ce9f2e78a2662d12260b5b7f2854ba1cc6481244c0096e078768068646'}

DELTA['crossing342']={**DELTA['crossing334'],
    'WayfarerRuntime/Public/WayfarerCargo.h':'da9c4bfe0de1c338d9c8f7d58d6d30ee504547ee547d6beea7f3951d472b6514',
    'WayfarerRuntime/Private/WayfarerCargo.cpp':'e487f9f66b2a9c5c66576855889b77f8ddfafcb483e3c96af6d98e1d0aff2202',
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'ee10a503402fff884a2d452ad645f534c3a3c5d42e024948172142af59287666',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'ccad9aec679c06fa88c912cf5ad0b3fe8a8ba64355952a2ece61e2dd986bd259'}

DELTA['crossing343']={**DELTA['crossing342'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'bd52c60fc7dc1c63aa6c62191d49937b8df7387ed1e80f03088576a0493c8a49'}

DELTA['crossing344']={**DELTA['crossing343'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'b918f4e16661e9ae5a28bbda4f5d019677d044f6ff38390ba6170e082c867e04'}

DELTA['crossing345']={**DELTA['crossing344'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'a52726c75a8d0cf6c14b646dbb32aa4d8933ff6aa59ecf4747201714cc7757b6',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'ce7f0ab2f54f927a57814bf18b645e631848be128fba5e95ab70d815cb6a77f7'}

DELTA['crossing346']={**DELTA['crossing345'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'cefe9e3f35540764a016d1edb16ab3869ea352cab0e86c200a0583a1f66405be'}

DELTA['crossing347']={**DELTA['crossing346'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'8c599039426fb9e03902fa07db1e60a6898f2d81de6979eb19c9ef4dd2009904'}

DELTA['crossing348']={**DELTA['crossing347'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'1273cae6b7766e7df7626863549f448f2fc306fadcb02ecc457287ef9da64560'}

DELTA['crossing349']={**DELTA['crossing348'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'b48bdaa2f60f8b8c3be4318f1c3e07f0c1479e25c2f6a9a025de186bb67943d7'}

DELTA['crossing350']={**DELTA['crossing349'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'9e10f3a4189f318e275e2843c73756df129ff173902fba683e2a370bba3dc1da'}

DELTA['crossing354']={**DELTA['crossing350'],
    'WayfarerRuntime/Private/WayfarerKestrelHelm.cpp':'76d992721a5584fbcedf46d177c6a5628762595dfce4ea1c034668ff2c503065',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'256ac605a0f427d63f21243c784c8ab86f65b0b112f66ffe706a53fe1876e5f7',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'5b176f1f060afd5075a7156379ba53918202ca3d76c77df43123d92cc3db4de5'}

DELTA['crossing355']={**DELTA['crossing354'],
    'WayfarerRuntime/Private/WayfarerShipProfile.cpp':'439a98c6bc79422ee58e9f750882ae4cdb6ad2e47ae6b0b1ca5e77e21a6b19b0',
    'WayfarerRuntime/Private/WayfarerViewTrade.cpp':'b77d4ae3ef65e1912c59c195732be331e815a6a14156c8a06f1c79dd023d4a4e',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'56646d746a84393bcac9596f5a51852e5931664c73e2f4bf6f3080073f043234',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'3bbc5386a04dfd207a5601a51963e48df03cc85e8dca607def9228f139dd5383'}

DELTA['crossing356']={**DELTA['crossing355'],
    'WayfarerRuntime/Private/WayfarerEngineerPawn.cpp':'f74927d6be23680d5ec6681e60d822e8267f62efe39c2b55afc7220576c1912b',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'d30d862797b0e1004d555b68f21373a7cf8064e9d62ab99858ec101aef9a6d42',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'e89ecc1bb0632c18c1b63587bb952a826c8adadd892859204a5bbefee676fe7d'}

DELTA['crossing357']={**DELTA['crossing356'],
    'WayfarerRuntime/Public/WayfarerBenchMotion.h':'f13f4f15a8fceb5256e2a0dfff42863417d1fca309a7082ab3b2b7496dbc2100',
    'WayfarerRuntime/Private/WayfarerRobotVisual.cpp':'13bbfacc5da5d2c21ed133c5168843f9c2087f82fd6f5de283ba4c70aa23f744',
    'WayfarerRuntime/Private/WayfarerEngineerPawn.cpp':'9eeade5160fd4cdb64aaff0390718b2665afc4d485b3d50673c1aa4545a462c6'}

DELTA['crossing358']={**DELTA['crossing357'],
    'WayfarerRuntime/Private/WayfarerRobotVisual.cpp':'9329fc4b8448cb0296655021b9e92125edf898b509bfb55373befe81cecef681',
    'WayfarerRuntime/Private/WayfarerEngineerPawn.cpp':'e2a56ec9c73fe26dd9e2631c6d7b0ec9f4260fcf0e1d094594508ea7a4fdcb0f'}

DELTA['crossing359']={**DELTA['crossing358'],
    'WayfarerRuntime/Private/WayfarerEngineerPawn.cpp':'c57e94b7621a5366c4dfbb31a78be31cc66ac1d86fdbfab36266e48f3f67c413'}

DELTA['crossing360']={**DELTA['crossing359'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'934ba49ad090f927320cdd336cb8955eef76494f8040deb2851e9352c1df5220',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'cbde473d260050b94aafffb17b4637bce0ec671f250f640f644cf136d471fbb9',
    'WayfarerRuntime/Private/WayfarerGameplayEngineer.cpp':'353ffbad9e7a050b3ad6b12bc185d4d65d64b1d13e88fb2fdb482a795048b990',
    'WayfarerRuntime/Private/WayfarerEngineer.cpp':'f0049ce0a26efc87b94d5c2669d549aab5c2c03c06cbf8f792bf4be75aefe127'}

DELTA['crossing361']={**DELTA['crossing360'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'29ef6aebbd484cdde38c80815924545112877903c2176639a4f6d20dcf725d80'}

DELTA['crossing362']={**DELTA['crossing361'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'18eba0f93892cafb1668a610c51549df2a653768f0fef84291021e323e656f64',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'47a0244a83613abebe4d62f77b557b4f4afb9a49de7105a0fd5cf5cd57eb8635',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'4500395f61117de5137a0860ab498950313f5353fe65253f3ef644088f4ad350'}

DELTA['crossing363']={**DELTA['crossing362'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'8f49f05191e4a1453630eb29c610d05e2f55d6a4ef87062b915c02332b68cb51',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'0fcae4808986957115ea2c29711b01cabfd25c9f8c6f684827c03b7cc3bf8e06',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'dc67bf4011de55a789ba076dd40bae818e096867eb940b64939196b5b4e6054f'}

DELTA['crossing364']={**DELTA['crossing363'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'8abe707a23bdd813a10ee05406618e08c5f7a17e7b9d7a6a0e6ce8e1c2478a8c',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'980b382297417e2805076f580b87a73cf7685935b2821d1bde74310c02f10de7',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'ba01c8df11a05554386c2f33aaac9a0fb455963a3c32a1f00e2d56332313bb6d'}

DELTA['crossing365']={**DELTA['crossing364'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'eab2030fad8983158990bfaba41a05ad1c883df0307679ec8513ad3b5928a3a8',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'b0dc599f2ff5e50068622c0e1d1f6051d1ff1deb5323e9590863fd23df97a53f'}

DELTA['crossing366']={**DELTA['crossing365'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'ea775038f59ec81058b53d4cc25e2337e8c432a3e1c75766af6583e0ddb336a5',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'0e13bef9a6b951372af671888b2b78d83de72c0e21deac161c58973ab603b134',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'15c76ce10f1127bbbed34f571d1363cf22ddf5cd39e0450406fe955aa04b04c9'}

DELTA['crossing367']={**DELTA['crossing366'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'e7b5267cd9ceca20ea4081a894ecee6cd37c0b0003c4f2a4ea8e45d9cfdf0049',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'6ba796eca00c08b818f3206d670108e9db7e3f3cbd2d430081e1988941458917'}

DELTA['crossing368']={**DELTA['crossing367'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'d4c110ba9e47fb6ce9b41703c8a0188c5314cef3fbaf508e62879d5f7871853c',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'dbbee055cf165812c795b4865bb93afaf3e4c35f5fbe0402930c1a01ce676424'}

DELTA['crossing369']={**DELTA['crossing368'],
    'WayfarerRuntime/Private/WayfarerFlight.cpp':'20ab49352eb3fbd47ed3f988da31fde91fce27b4f52805c066ddfa856117cf54',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'bf60478786f0fff97098d8dc1e6e0c8aae25a51e85d0e17ed5307a7cd0b0d783',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'16ff445480b330733bcb84b45df8b74642c7c4ce98bdf6e65052fc7746d594f5',
    'WayfarerRuntime/Private/WayfarerGameplayStellar.cpp':'16144453ff09c80adc3b9904361c32e063385baaa7cdd9fd079049613c71939f',
    'WayfarerRuntime/Private/WayfarerSessionStellar.cpp':'154701179cf934a6053f835404a374884c38404535f330d09644ecd69c8cef3d',
    'WayfarerRuntime/Private/WayfarerSmoothFlight.cpp':'b7838438245ba812fa265efd9899335f45ce46ff609eee0cf84b0aab9a4ec271',
    'WayfarerRuntime/Private/WayfarerNavigationGuide.cpp':'860583eae8ddd2a09db9308c505fcac24273ce4bb744851b5434e6c576ac3b73'}

DELTA['crossing370']={**DELTA['crossing369'],
    'WayfarerRuntime/Private/WayfarerFlight.cpp':'0b75ecc77e5848820dafc11bcc82a318beb5e53d0d304f6c03b39f2702da62ef',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'3d4b14cb1adb3dc784329aa2f6ea7c2760120130be80eca95af60bdc59df5de7'}

DELTA['crossing371']={**DELTA['crossing370'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'3ef72860a482a628da28a7a54202d71ebc12291e35fe17ea8d3749dd1a9c0873',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'ec662d08a3d49ae2ad5302b903b014c26b19484b3ead35a0f06687f40dc90323',
    'WayfarerRuntime/Private/WayfarerNavigation580.inl':'da4806f0d575c42cc6092eaa81924c589e8f2468807da3f8b297d109ed01ddb5'}

DELTA['crossing372']={**DELTA['crossing371'],
    'WayfarerRuntime/Public/WayfarerEconomy.h':'4a4f8d79deba478b26c9757932e0c28866c9907e7065296d55145b6cc556f179',
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'d655d7c4d1773180f981053514193d1d5de6479d41fda0802290ae1d2c9fd106',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'d417ad2262171b0066e55b68c36c73fe896364ec046c9de19538a62c0e38ddd2'}

DELTA['crossing373']={**DELTA['crossing372'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'5cb7343221ab6c4e6c8549b0d00be296c68c58e5c2017142c142a1d093210a36',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'ff21f8e12bcbd085ddad0c3fc3051f9cb975bbdb974b1a00e0803d13869f2204',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'401166e88bcdf5f3980337f227000461817c8310ea48c8d234795a390d334e95'}

DELTA['crossing374']={**DELTA['crossing373'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'72f834841a1f26e4a4f39534f5721286c3609d333c338d99661a973fc0157bc5'}

DELTA['crossing376']={**DELTA['crossing374'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'129114716d72fbb3d146683c4bd7f2745527ec9a715a455902c3e691e0d52957',
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'cd74d9c58b1df8df95fb4e59bfdd0e2974b7bb080eeb75f930763d6c1638b836',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'3530cd410945072501ebe706eb5fe6ce0740428140d6eddb84639e0bb0e701b8'}

DELTA['crossing377']={**DELTA['crossing376'],
    'WayfarerRuntime/Private/WayfarerGameplayStellar.cpp':'7dbd2dcaccc5a772b286d33b7f23d7a8d62f760865e06ac022c5df71d79dbc06'}

DELTA['crossing383']={**DELTA['crossing377'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'14625326bf8ebef9254896f949eee52030447b7dde8cebfad3983f92c8efa076',
    'WayfarerRuntime/Private/WayfarerNavigation580.inl':'eb8f7dc8ac9d6213441e11f76345ce29adbb6ae0c352c29f53df0acc98a02965',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'2da0e90915dedf32e0533c3df289782787b9666fa2ebd2e46eddc9fa7c9a611d'}
DELTA['crossing384']={**DELTA['crossing383'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'cd0b17a373e05f7322b8ae766755dfc9b3c91128bd1c7dbdb8ff6bc46f79925c'}
DELTA['crossing385']={**DELTA['crossing384'],
    'WayfarerRuntime/Private/WayfarerKestrelHelm.cpp':'19fa3ab18f3e552954f2df8afc6fb52c05cb5895fe91e0b0ad1f74d1eacadcae',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'291f8a21585e96816cccb9baa41b4e5a0c0ee72464f68d996308f630e4ee36e7',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'2482f24f2629c070f4c57da6ac093996f80465461769e4a1232616580b76964b'}
DELTA['crossing386']={**DELTA['crossing385'],
    'WayfarerRuntime/Private/WayfarerKestrelHelm.cpp':'55858723a1a1d74d0f05efb34fabd4133c84e5cfd2a3b90435e502d46752b931'}
DELTA['crossing387']={**DELTA['crossing386'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'ce8ef5ec95d45ddf27be5fc2c2c806f22dbd4383bd65de4e9d3271873e718635'}
DELTA['crossing388']={**DELTA['crossing387'],
    'WayfarerRuntime/Private/WayfarerWorldReference.cpp':'f6569a34b85ac289adfe1dc661cb7b20138647cb9164a9d7c6b506d80ba98c5e',
    'WayfarerRuntime/Private/WayfarerFlightVisuals.cpp':'3c868edb8d40058336eb16a2d0a37ef8066e876a94832b3f5ec3ca82474ecbe0',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'d9a91b9a1b5d61fceae74c07824a261cbe41a6db50c0bf5377a30a1f412bc091'}
DELTA['crossing389']={**DELTA['crossing388'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'6d1eed38559da08ec31704a23cbbe89c11979e2fd40f0e0d699d3d3b29eb301e',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'1fd0396ec5fec1dce138ea7446e8cfebf352c77d41f174d0321696158c90de1c',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'6b0d115a9851396e25974293fc4b9f50875d9709195e729f4e74d684961af5da'}
DELTA['crossing390']={**DELTA['crossing389'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'34a0677b0932b88dc15acce0d66071f19f1f00dc3dbc3cfa1d34ae543e20aa23'}
DELTA['crossing391']={**DELTA['crossing390'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'1ed4ba008d4d9389f66976c904c5d40c75834c1ea27c940370021e764a0413f0'}
DELTA['crossing392']={**DELTA['crossing391'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'c193ca5cca83c689501a8012c9b24272621e065e1292ff08819288496ca63eff',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'a3bef7fb964ffd66d5ca7ff42056b0196d4ddb20207f9bc0496d023eed3487cf',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'85b652e4329c1b478fbc5a42733186c5fad28a00266e8524e1143b45c24e9ddb'}
DELTA['crossing393']={**DELTA['crossing392'],
    'WayfarerRuntime/Private/WayfarerSession.cpp':'1f6678b0d7ea3efd398e7c48e9e7b0eb3fe5091b4fcdd8ef2df3ee61743502f7',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'4f2e80cc5cfbe429303441031608cc704c2c557e847186c5a9a726bc3da9ed4f',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'ab2a41a78f7eda5355a255419852dc4e6618baaefc392136a8f02261c6d0573b',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'5adb3b06b70ac0517fb39d0e159ba4b9c74195f737abef5d890e137ae6671fd3',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'223be2001031dd20e1e25144ac375a4e1db724308f19b9762dc062869e27844c'}
DELTA['crossing394']={**DELTA['crossing393'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'559fd51d4ec8b78af1d07ec6f021ecd1c8758e2a092d7e1736ac2d0422ed001a'}
DELTA['crossing395']={**DELTA['crossing394'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'ccea33506e731d57fe40066d481f83d8f43dae21dc35a65d869ac629e1169383'}
DELTA['crossing396']={**DELTA['crossing395'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'0749d05ad9954e47a1ce2971bfc2ef89f4a682fa5d4921579b5c1ca9715b428b'}
DELTA['crossing397']={**DELTA['crossing396'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'816d9edf96f26ad18fe46c5d99663614aa37ff9ff2940a5ff01baf6b96e06fa9'}
DELTA['crossing398']={**DELTA['crossing397'],
    'WayfarerRuntime/Private/WayfarerFlight.cpp':'16b9c82f9472e6b1a23432dd1ca28a204c7b0e7b09edd4715d569ceb949aa656',
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'13a6b7147c49656ca8eea78989d01c3a7bc41af1340aa8a041996a802e2ed97c'}
DELTA['crossing399']={**DELTA['crossing398'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'796dd655f4d7625dc9c25819b64bda6d17afe5be06bbfdcd8154dae90056b34b',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'d0ccfd7485d19f54c08b8301ecf993c4f16f84a054730243a078d71fb3d81cc9'}
DELTA['crossing400']={**DELTA['crossing399'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'49d48115d8dd765acb5faa3701ec117a6f09ec83be45d49dcc365dc795fa0f07'}
DELTA['crossing401']={**DELTA['crossing400'],
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'c91de77aa24dee56ebf57f78622d762bdfaf565bda5dc12eaca88650fe4d5f49'}
DELTA['crossing402']={**DELTA['crossing401'],
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'c24d254c87201613b712d05d20ab28b6fb2ed434406406e1338c2d22a1a5df31'}
DELTA['crossing403']={**DELTA['crossing402'],
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'db01ba378e8a6ea3a6f79536839092eacc74aec1dd96084e635f1c25449f44fc',
    'WayfarerRuntime/Private/WayfarerWorldStellar.cpp':'84304fa0bbfee089d4b39c51595bc5d8e89fcbb78beaf858431f4650185601e9',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'4bde7ea1aff6550a0f809405a436e7ec52c195faef7a2269245fac63ea7350e3',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'c885adc47eac4cd725d8e1de1e3a27940546f4154455cce872ae47734dba3e78'}
DELTA['crossing404']={**DELTA['crossing403'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'48e76a4cde0b517d165b86633756aa37da4c7d914cbc6e4c1dae6835ada214dc',
    'WayfarerRuntime/Private/WayfarerOuterPorts.cpp':'d9a643ccc2e282590f34d3e648f30319b36ce5d4ea817bda79a9c1e86eb40240',
    'WayfarerRuntime/Private/WayfarerSurfacePort.cpp':'a25e6cb2547a52697f0615b8aea1e3a4acc96d5b8ab9d46be9bf818163fe44e8',
    'WayfarerRuntime/Private/WayfarerInteraction.cpp':'57b120afb2a6db9c558245e832bbdbdeb28fa7fbe4381c1b092ad41983c8f253'}
DELTA['crossing405']={**DELTA['crossing404'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'b7ed9e2896dbf6e1676049151d32b1bcf46ed70ed9389f35dbc5f22aea500e22',
    'WayfarerRuntime/Private/WayfarerStationInterior.cpp':'f2f65937512215d950c1611d1816f93584f8ca0d6b3b991394f58eb5b000410e',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'96fd77a755f13a2fe03670a25f30ef220fe8568cae559c531e7ed326dbce0f2d'}
DELTA['crossing406']={**DELTA['crossing405'],
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'b215af25cee87a3bd2df0dc66b00428ac84182ee7d26f54cf5e021e77a59b34c',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'3a244d08a2bbdeb2a7aee357b85bc6ce8020a11c376e6a69ee15872a7aedb3b2'}
DELTA['crossing407']={**DELTA['crossing406'],
    'WayfarerRuntime/Private/WayfarerCatalog.cpp':'c5368bc4aac4d158f115bcf9816b2d5490368ab058cfe4792739ceb3edac86e4',
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'66a8f27d4172a21f65091df63714651eccea3489451c52cf4376e98e18fa9f7b'}
DELTA['crossing408']={**DELTA['crossing407'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'f268d69597718e23a4a37611f031188b5adb6e47f8a8e0b20bd83b437a54e364'}
DELTA['crossing409']={**DELTA['crossing408'],
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'7ce4724b218e7fe16b8b195c8d45f89804bcbdc418af78d2eda3a1a135eafb8d',
    'WayfarerRuntime/Private/WayfarerSurfaceArt.cpp':'0053fb60bde59fcf31d37caf1be52c58b60df5e1609c4f05c991fe9ba9078a16'}
DELTA['crossing410']={**DELTA['crossing409'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'496e773c8c0d6c8af9af680fd104f7831382408e59a3694c2a063fa86ba054dd'}
DELTA['crossing411']={**DELTA['crossing410'],
    'WayfarerRuntime/Private/WayfarerFlight.cpp':'7730853d2295d2210cc70e5be85e3ff12d5b04ab83dff65e2103115e96f4866c',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'b04ee33da5df38dcc0cafa040bbb7e9be34575b263c6bbb907680e71071b6c3b',
    'WayfarerRuntime/Private/WayfarerGameplayStellar.cpp':'8f8bb8d3f8ef4a5d23cb3c9d9395c2a88608b50dad69d470abfb8cdb6b6f7b41',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'4758322ba566ee5dae8d86465712ce3ddcd2168a9430659fbe8a960149381de2',
    'WayfarerRuntime/Private/WayfarerApproachFeedback.cpp':'b9221a184f39a9290a78be9f6204348049c6f55b9014efe00094b775aab1e4a4',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'b1b9e21b0de1bc7d476cae45411e929349499a6437d9bd71fce864e4679b73d9'}
DELTA['crossing412']={**DELTA['crossing411'],
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'f8744124a3b4dccb9a3f2d407c25cebaa350633410314d2999160d393cff4a1c'}
DELTA['crossing413']={**DELTA['crossing412'],
    'WayfarerRuntime/Private/WayfarerBugReports.cpp':'03ce09b301482f7a6509fef5c4e88ba6c16bc4d56fdebc70487b2ac35f741e99',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'be76ea6718f0c56de04fd8ce69c8347f9d9571e3d7cec904bf3fe4e8e00ec465',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'a422057c8b30154a674900f44270f76b0d02d03a0bca96a7ba03b0dd5f2b24c3'}
DELTA['crossing414']={**DELTA['crossing413'],
    'WayfarerRuntime/Private/WayfarerBugReports.cpp':'ae98d60f7a49c4a3216f73c805a808be2b688661df2afa2d65e8ac5165ca721a',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'e3b5f7b56f1b8bda2cd2e8e3345f3df5011ba22f421b614d6fb4cd5bed15516c',
    'WayfarerRuntime/Private/WayfarerCharacter.cpp':'5a95ee1a0d945ab6193056fdae6c42392c4382a43c1a46e766d27738ede6149e'}
DELTA['crossing415']={**DELTA['crossing414'],
    'WayfarerRuntime/Private/WayfarerBugReports.cpp':'c399a9e63ca904e848259aecf1ff6bf89cbc88a20cd6772fc4254afb9cdb5433'}
DELTA['crossing417']={**DELTA['crossing415'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'6ade13d51a9afa4fb4f5da338d4bb83a830231a4aedf390622820da33fa0dd75'}
DELTA['crossing418']={**DELTA['crossing417'],
    'WayfarerRuntime/Public/WayfarerSession.h':'22c7fef83783cecd7a6965270c37241ac0ace8e91c5c19e89ba1fc3822762c4e',
    'WayfarerRuntime/Private/WayfarerShipyard463.inl':'21be2f3ee07462962659f01c3de0361f3f89ebf81f756730b1702c4ee911bdc1'}
DELTA['crossing419']={**DELTA['crossing418'],
    'WayfarerRuntime/Private/WayfarerShipyard463.inl':'e6e2fd6ab49fdab38ba50e299bfa947fec8b407873d6996673af497c66db6294'}
DELTA['crossing420']={**DELTA['crossing419'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'921a7a50edbfe511e1905638142437b81c3733162b850b00e45ea73f797dc9aa',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'3fdbf9b2d200260558c02861f815e2565e90c19ee0e82e88dccf545fcd76f745',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'a82a435b2d80917e3df66461bfa00a538c1baf8da05d45238ef78d2fb9ed1bb7',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'b34287562929d9fe5b6fe128284c767da93199dacfd69e448d5f3df1b11874d0',
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'c9cccf3219fa2b7bb12d8d0a307c0688bf056986403185fdb7ae21c047ece5c1'}
DELTA['crossing421']={**DELTA['crossing420'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'58846d9b6c904070f45a3c3522e09f4680f96745c2d623420669a6a6f3292ea8',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'3fdbf9b2d200260558c02861f815e2565e90c19ee0e82e88dccf545fcd76f745',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'14e98df56293a5a19f86978f758c5efcdd3bd2031d7d35763f72a3a4f27aac65',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'4d3bba6f780d49a2f2bee71bf209a700d3e498201e0e931ddb7d44669c2165cd',
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'770c8df3260acaa2e9661f492fbcf872a7eb836bfed72e57a08b02af6b98f42a'}
DELTA['crossing422']={**DELTA['crossing421'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'c9eb238cf26f5cfc21364e597046b923c80be35bac063c6278a5266daf120a9e',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'3fdbf9b2d200260558c02861f815e2565e90c19ee0e82e88dccf545fcd76f745',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'14e98df56293a5a19f86978f758c5efcdd3bd2031d7d35763f72a3a4f27aac65',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'4d3bba6f780d49a2f2bee71bf209a700d3e498201e0e931ddb7d44669c2165cd',
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'770c8df3260acaa2e9661f492fbcf872a7eb836bfed72e57a08b02af6b98f42a'}
DELTA['crossing423']={**DELTA['crossing422'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'53d5408059356d32473dad4258385728710c9a1af40675a3755ecba5139e622f',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'3fdbf9b2d200260558c02861f815e2565e90c19ee0e82e88dccf545fcd76f745',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'14e98df56293a5a19f86978f758c5efcdd3bd2031d7d35763f72a3a4f27aac65',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'4d3bba6f780d49a2f2bee71bf209a700d3e498201e0e931ddb7d44669c2165cd',
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'770c8df3260acaa2e9661f492fbcf872a7eb836bfed72e57a08b02af6b98f42a',
    'WayfarerRuntime/Private/WayfarerFlightSpace.cpp':'65f2bee4817162c3830ceab6297fbad2ab4b793f84bebda82d0c048a799dc559',
    'WayfarerRuntime/Private/WayfarerFlightVisuals.cpp':'ce264281655f32282e2bbc193c4f9c17f4f3a75c769702cf688a9fd0545087eb'}
DELTA['crossing424']={**DELTA['crossing423'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'1c5ddfee1d4d5d955ddb0d7ec023db05e6a8da4572a057b96f2245f2cfa5fc74',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'b5a67f1c97b1b73b9923222a6d35295cf31c9086f2394bd2c3e6247b7bd5217f',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'f391660ab25ce724a2b65c4ac1bb525daed8fa2229abeddc5522cf337df250df',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'d1a3f19b3e9debd36abed17fd5ea48cd3bf596536d263bc5a9dc657e9a7da398'}
DELTA['crossing425']={**DELTA['crossing424'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'302d644e056a9ac2fcf428a8b6d66592738fac676be987c1592ca617e04eb18f',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'b5a67f1c97b1b73b9923222a6d35295cf31c9086f2394bd2c3e6247b7bd5217f',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'457052545b305cb50dd9b3a4178ea89a584f84c2dd87dcd1e7c3f7b94146466c',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'873af5f5ae25fcf73f575863388f426f44e048a400080069bc13127151faa0af'}
DELTA['crossing426']={**DELTA['crossing425'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'c29397ab91d624984214c8fce80e06d9ed2f088a12c55f17802ef852d271828a'}
DELTA['crossing427']={**DELTA['crossing426'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'420ef0f812d1e8e76211a7e26fe9ef818a2d27dd8f83db5dba2b639a1628e668'}
DELTA['crossing428']={**DELTA['crossing427'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'ebbeab3a074fda2ecb5768a462bfc9f13a2967be981058b8d2b40bd0001c719e'}
DELTA['crossing429']={**DELTA['crossing428'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'2a021d445b5ce5ff97ff7e09c59c370988541523f0bf18d22337b588304959ad',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'1f91b4c5e4ec8ada2b302652d78a657d0073d291905def9a084551a37b9d1211',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'722c56bfbf834272bc36193f1a5943040dad93f418564572ae89604765e3df5f'}
DELTA['crossing430']={**DELTA['crossing429'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'8c578730e8fca2bdd4b575747df2bd603c176d818bda263b4641e85a52f8de55',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'fc4d00522d7d274cb9b2c37b62a89e868ca25190fd37e223e6056d7f9734c5cd'}
DELTA['crossing431']={**DELTA['crossing430'],
    'WayfarerRuntime/Private/WayfarerKestrelHelm.cpp':'ec6c97b7cfa94de0e4d1057bec57e67a82a2f4e324075f7f051096fe5954b5e3'}
DELTA['crossing432']={**DELTA['crossing431'],
    'WayfarerRuntime/Private/WayfarerCabinPresentation.cpp':'f6392851c849f2f1de6f09bd9cdc8c9103606bf6c193da8e89002fb97b8493e9',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'66057e3e819a1eceb68b086b4b4cb9f88c23f413c669a58ee2bd1eebae6c4651',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'fa5cb47971a2ca4ac3e6f83dae0f2d40b277b51d9fedd6608b6dd4b03a25f685',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'3f16d85a948f26ba25a41c61bd618eb2398351332276bebea6df36caba8a7e5e'}
DELTA['crossing433']={**DELTA['crossing432'],
    'WayfarerRuntime/Private/WayfarerKestrelHelm.cpp':'dff715f698eb84fae55b62ba370da36ccb6b43723fc603dd7504ccc29743829d'}
DELTA['crossing434']={**DELTA['crossing433'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'07e031dfd011b8ac6cf7944ace7258d4a7052b7022738bced15c1b231018b181',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'af276cd61d32c039472cea16040e183674c46bc49013311ab1a7fe46b020b31b',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'ec0e8fdaf1eab9dd46891f6f12211d7edcf2f957656f1ec0e9e9b6659644f751',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'05406986a553d5e132dd1f153dd19c1c61cf7a619e0139c98e7277cfa041bc26'}
DELTA['crossing435']={**DELTA['crossing434'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'2285ecc7e755f9fa7ee88c9d27bc8ab5b1e996a613f12072982fcda3738511ed',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'ae8ed52cfadad6ec4015190e91bf3649281250160f665983773a88fdde0cabb6'}
DELTA['crossing436']={**DELTA['crossing435'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'8f01f84682f7180302ba68545a36985ddf8c3d34faf51c96f556ef15acd0de6b'}
DELTA['crossing437']={**DELTA['crossing436'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'30d60f0c0a226ef9d4e7558dab4f1d450ed1b27b44e0f90766c0c0be98f75f9d'}
DELTA['crossing438']={**DELTA['crossing437'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'17cb3557f73b8dffc1ee8b48f14756635502d9a4abb9af2ab92f26fc0c5a6a6e'}
DELTA['crossing439']={**DELTA['crossing438'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'6823e4f7eb9d101b3e0aa81034f3608c3a0d8dee45cf2370470ee3cddccd30ea'}
DELTA['crossing441']={**DELTA['crossing439'],
    'WayfarerRuntime/Private/WayfarerCargo.cpp':'9ed44526b9bf2f3874c2cff98b603bd07d6ffb63d731a1233e3b844899ce260d',
    'WayfarerRuntime/Private/WayfarerCargoLabelPresentation.inl':'be9fbdca9ba2250462b2281f7470c588244257ab6b268cbfff6ed3b5323b10d2',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'027692c069f7d6fa435a82c2a0158560886bac432e9559b018745d1b62fba440',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'cf26623ed0948300d21aa90b2b6f48006dcb653126c07a53d4c9886bffafb760'}
DELTA['crossing442']={**DELTA['crossing441'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'0c9d5c678b4a49e0dedbd441dd481395439fc97ef4302ad1e7d4b624c13a2d29'}
DELTA['crossing443']={**DELTA['crossing442'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'a5b39a20e3a9bf4abc983828e365bb84037b1d381bff8c7662197ac02076521d'}
DELTA['crossing444']={**DELTA['crossing443'],
    'WayfarerRuntime/Public/WayfarerEconomy.h':'f22efdb9ad511a222da4957e6fe225cf9e8861c3a25a01285c634960c79ca315',
    'WayfarerRuntime/Private/WayfarerCatalog.cpp':'6ee9beaf8763918fe1541b928fd2250fc0e7f1910f35bcb5b790b312e3397dda',
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'279e901ea21d253c6f838649efaec68fba8bf7649662696ad3fab94f21c22850',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'04b340561000e7b6466d43af3b75f9530b56acd0eb194fd09c34eb2d1b6fbbdc',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'297dc49e367b67556b8f5924084df92f8826358da390a8d7d932ae972f66d165'}
DELTA['crossing445']={**DELTA['crossing444'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'12a48262a15ece5d05b5d347320bf86ae50c468436d31f5b55a662ac8b6cb856'}
DELTA['crossing446']={**DELTA['crossing445'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'a2e4a1dd4b298bd71f44ae1d3c8e65836251935a301784b7fb50730eb4cff231',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'695fc3b03c9bbcdbe6ee0845ab6991effc4db52738e24f49beed12b615f12e13',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'6327a6d10023fb24b449b98a6daee010f150d938ed333b83cba52205f3141d3d',
    'WayfarerRuntime/Private/WayfarerViewTrade.cpp':'d544da5e7d8e5ecbadfe8acc496bae7632af1ef27d8e384a7bd0fe39816c2baa'}
DELTA['crossing448']={**DELTA['crossing446'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'a0068d3c92c39a19402a2854b62a6d03743e3c2336b3e503b5eac67223dbda88',
    'WayfarerRuntime/Private/WayfarerWorldReference.cpp':'5e043352d6e1493641480978e0463ff499806f107771a8ac561a762628bcdc2d',
    'WayfarerRuntime/Private/WayfarerGameplayStellar.cpp':'ed5a99df3c29f46ccdb5903af625ef7cd149a247d27c002d65a7713b56369b87',
    'WayfarerRuntime/Private/WayfarerSessionStellar.cpp':'6cd0ceea03fa2bba696c1119d55687d58c49442d001a788ffac684dd6ad10bb7'}
DELTA['crossing450']={**DELTA['crossing448'],
    'WayfarerRuntime/Private/WayfarerRuntime.cpp':'fdd0bb6360a9408b98fed6357c6d145f46ed4cce47a739be01aa23daff27e76b',
    'WayfarerRuntime/Private/WayfarerPackageAudit.cpp':'742383e03d256608f087e6d22e1a90117eb6c6cdaa37b7d24d1847bcefea61e1'}
DELTA['crossing451']={**DELTA['crossing450'],
    'WayfarerRuntime/Private/WayfarerCatalog.cpp':'e93052df90e2146b939e70f6d34dc537690c4800a92866e0752ce6f7e065e0a6',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'836ba071bf2905b4ee31e0f1309b31346e16bc48b21daf91eac9b46ce4a5688b',
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'570e6e59566aab2216eeadb690dcf3c84ac3ddd43ecc194dce7ac2865fb47269',
    'WayfarerRuntime/Private/WayfarerShipyard463.inl':'1ba3d0015bc465a72af0806598a7e6106d5f974108a15a5ed68fa8db044bfa45',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'4fe1111ec96dab055f256a29260b524513309396c9e5af9490c307e1c554954c'}
DELTA['crossing457']={**DELTA['crossing451'],
    'WayfarerRuntime/Private/WayfarerFlight.cpp':'94cc17e01fee706f361a09aba0265ad8b49e09ab731555c1e3deafe6e2aeb52b',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'f27b88c2005b43626c049a9e834b9950ce6d63fb3e63727b6706cf57bff98e88',
    'WayfarerRuntime/Private/WayfarerGameplayStellar.cpp':'16bfb5c64a67bc8acd63167ae649dc5bc93df1d348d65245b5f6b967988e150c'}
DELTA['crossing458']={**DELTA['crossing457'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'c800da86224494eeae5a39fdd44615660e11e6adc1c8f621c36772c8f48b824c',
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'ce844a58bdc638f2c71e5fab3553d5892a0632418dafede7fabf23ffe9cd7f53',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'693a877f7ecce036f7aeecc64726ccf7d4907367a29ae31fa03ea0bdfa4a504e',
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'ef87011d997efcffb653051c0a023647d65ad470758ddca47308cbb7b4bab29e',
    'WayfarerRuntime/Public/WayfarerGameplay.h':'7adae269ae8b1a7ee596eccd3e936c721481720373ad3befbf176daa70749bef'}
DELTA['crossing459']={**DELTA['crossing458'],
    'WayfarerRuntime/Private/WayfarerInterface225.cpp':'206b1c4f2aa467ba0998547307265f0c43bff3b5288a3549a2366e861c4d4c60'}
DELTA['crossing460']={**DELTA['crossing459'],
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'ffeb0e3a5735f2e9fd7fa0e873446888e2bd75b1957e0e1066e69dce841e5aba',
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'c6f76613cc39a31fcb4465fc4193cd01463135bc034c4e6e322daadb66e58150'}
DELTA['crossing461']={**DELTA['crossing460'],
    'WayfarerRuntime/Private/WayfarerNearStations.cpp':'f992c8f2a6a8048b3fce01084e78351ee664b350c3aebfeddf1dd185f022d8be'}
DELTA['crossing462']={**DELTA['crossing461'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'90dda49d5a74984401ee782b012965a0c86942d6a691063721b9e90d03af5d32'}
DELTA['crossing463']={**DELTA['crossing462'],
    'WayfarerRuntime/Private/WayfarerFleet.cpp':'6fd993eff4d91770b453b84e481c1a47d1db3b18f26a3e47d190293f6ed7ea35'}
DELTA['crossing464']={**DELTA['crossing463'],
    'WayfarerRuntime/Private/WayfarerNearStations.cpp':'133d7ba919a0ff045a63a78ad706cd770ffb930124d801007f55efbba03c93f5'}
DELTA['crossing465']={**DELTA['crossing464'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'64f6bc49d8113865edcf7c912b742f152c1fb73387fca17842caa5361ad46853',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'c394ed48e30e851dcd1785eaa6991ec95712cd32ce20bbe9b712fd8a6a9c7823'}
DELTA['crossing466']={**DELTA['crossing465'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'995f2f03672541664f98a51e6ae7637a49fc8796fdb7355c9bce6fa4e8605d46'}
DELTA['crossing467']={**DELTA['crossing466'],
    'WayfarerRuntime/Private/WayfarerGameRuntime.cpp':'1010dff42567d5201ecb7574dbd83480b240042278e6101731bf00b5b2c40342',
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'fcffcbc4ac625603c6a8375319829cc71911a47470260befd4fcae8861fd100a',
    'WayfarerRuntime/Private/WayfarerSmoothFlight.cpp':'503b7a3ff2ad1788bb510005a82ae8e513efa7acaf878e32830b855cbfdef65d',
    'WayfarerRuntime/Public/WayfarerWorld.h':'333d3c8be4bccace5537dca2a2b051bd08c5efbcbe8b5551ef58132def2b32c6',
    'WayfarerRuntime/Private/WayfarerSurfacePort.cpp':'e07afc6b4a37d3d3e885f67b10321318d45417f8aa8b87ee934332b312c5b2fe'}
DELTA['crossing468']={**DELTA['crossing467'],
    'WayfarerRuntime/Private/WayfarerSmoothFlight.cpp':'f44868011aaca3f86e8c175d3b9bc8c4acced28d776ec73409b078617bc9ff2b'}
DELTA['crossing469']={**DELTA['crossing468'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'45d6b1a84af489871189e3e82130c8bb3d1d09bb7ee64be953d052d78541387d'}
DELTA['crossing470']={**DELTA['crossing469'],
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'a26b7e2b05fe0755b66c2c7f06cc6111621afa540e109482019469c5ffa68f54'}
DELTA['crossing471']={**DELTA['crossing470'],
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'361b43167ad4566e29f094d841629fa77d2cee605b05467bf9f3f6e66bc7c97e'}
DELTA['crossing472']={**DELTA['crossing471'],
    'WayfarerRuntime/Private/WayfarerHangarSigns.cpp':'fc43efa0579a60461671694ed2b3b53cb20061ac0eb2815b406671e43aad701b'}
DELTA['crossing473']={**DELTA['crossing472'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'45d6a909534cd7b9de6bfc4faf32e73a0950363ddadcb423c49b41d1cebd12b4',
    'WayfarerRuntime/Private/WayfarerWorkbench298.inl':'e6301cf4e8c1132fb5ea3f7fafad96a2408cd90ea9b37cbc92d758e991ebe1d3',
}
DELTA['crossing474']={**DELTA['crossing473'],
    'WayfarerRuntime/Private/WayfarerClientHUD.cpp':'c54831f37febd8c9caf48ceb7c712e7593534c15c50cf4a9136ace0ae2283dbc'}
DELTA['crossing475']={**DELTA['crossing474'],
    'WayfarerRuntime/Private/WayfarerEconomy.cpp':'56b124b36741aab189f700c74359504143a4c9cecd7646d10f3c60a7a60f6a85',
    'WayfarerRuntime/Private/WayfarerGameplay.cpp':'548301b86ae0241f412e7027af7f4895eb5237362b962fedec690df8e5c2ca52',
    'WayfarerRuntime/Private/WayfarerSaveStore.cpp':'79dee465f9e06ff5612c9828a568b729553f14c76a5fa1606eb2ac7b2906a5a1',
    'WayfarerRuntime/Private/WayfarerSession.cpp':'5c8ea93a96487e58210ea60c0fd7320b5ba1e39811b1060662e3b08534f327bf',
    'WayfarerRuntime/Public/WayfarerSaveStore.h':'acbe2620a245dca346b7abe2b6371463626e8c55c84c31feadbc154366817aa9',
    'WayfarerRuntime/Public/WayfarerSession.h':'fb845fbb9f3934bb38af998eb58ea7476de29ce26a5eb65ec50ec210b45158b2'}
def verify_delta(tag, player, ref, build):
    require(tag in DELTA and build['version']==tag and not build['observer'],'unreviewed player')
    require(build['inputs']==build['playerInputs'] and build['videoSlots']==0,'non-player build')
    for key in ('engine','template','targetEngine','returnLight','zones'):
        require(ref[key]==build[key],key)
    delta=DELTA[tag]
    # Build id is the only per-edition token in this unit. Check the full
    # canonical source and exact tag independently. No list of wildcard files.
    report='WayfarerRuntime/Private/WayfarerBugReports.cpp'
    if report in delta:
        data=(player/'selection'/'WayfarerBugReports.cpp').read_bytes()
        marker=b'return TEXT("'+tag.encode('ascii')+b'");'
        require(data.count(marker)==1,'report build id')
        normalized=data if tag in ('crossing413','crossing414') else data.replace(marker,b'return TEXT("crossing415");')
        require(hashlib.sha256(normalized).hexdigest()==delta[report],'unreviewed report changes')
        delta={**delta,report:hashlib.sha256(data).hexdigest()}
    require(build['inputs']=={**ref['inputs'],**delta} and set(delta)<=set(ref['inputs']),'unreviewed source delta')
    for k,h in delta.items():
        if k=='WayfarerRuntime/Public/WayfarerEconomy.h' and h=='4a4f8d79deba478b26c9757932e0c28866c9907e7065296d55145b6cc556f179':
            # 372. Only the plain C++ ZGStrata survey clock. No UHT or cooked data.
            # Verify both complete headers and every byte outside that one section.
            header=(player/'selection'/Path(k).name).read_bytes()
            old=(OUT/'crossing299-play'/'selection'/Path(k).name).read_bytes()
            fence=b'#ifndef ZG_STRATA_1\n'
            require(hashlib.sha256(old).hexdigest()==ref['inputs'][k]
                    =='0110f24e1eff102e2de60c55fef6c9baed5bbe932e69cd79b27d09df0551e964'
                    and hashlib.sha256(header).hexdigest()==h and old.count(fence)==header.count(fence)==1,k)
            def frame372(raw):
                before,section=raw.split(fence)
                return before,section.split(b'#endif',1)[1]
            require(frame372(header)==frame372(old) and b'int SlideUS=0;' in header,k)
            continue
        if k=='WayfarerRuntime/Public/WayfarerCargo.h' and h=='da9c4bfe0de1c338d9c8f7d58d6d30ee504547ee547d6beea7f3951d472b6514':
            # Only non-reflected, in-memory yield state. Rebuild every native consumer.
            header=(player/'selection'/Path(k).name).read_bytes()
            member=b"    enum class EYield342 : uint8 { Clear, Lift, Gate, Fork, Tray, Cart, Belt };\n    EYield342 Halt342=EYield342::Clear;\n    float SweepTime342=0.f;\n"
            require(header.count(member)==1 and member+b'    bool StoppedByCrew=false;\n' in header
                and hashlib.sha256(header).hexdigest()==h
                and hashlib.sha256(header.replace(member,b'')).hexdigest()==ref['inputs'][k]
                =='46366e05a0e23435090b35970d63af7e941272b891806035fdcc2cedf9b79de8',k)
            continue
        if k=='WayfarerRuntime/Public/WayfarerBenchMotion.h' and h=='f13f4f15a8fceb5256e2a0dfff42863417d1fca309a7082ab3b2b7496dbc2100':
            # Non-reflected motion state only. Verify every prior byte as well.
            header=(player/'selection'/Path(k).name).read_bytes()
            member=b"        bool Reading=false;\n        double ReadSeconds=0;\n        FVector ReadTarget=FVector::ZeroVector;\n"
            require(header.count(member)==1 and b'        double Work=0, Observe=0, Pan=0;\n'+member in header
                and hashlib.sha256(header).hexdigest()==h
                and hashlib.sha256(header.replace(member,b'')).hexdigest()==ref['inputs'][k]
                =='6e745c5d4933d9c109a7d064b2f74d22451dc4c59a01cda79e864523dc7a5059',k)
            continue
        # T0107. Ordinary C++ flight staging only. Match the exact new bytes
        # and reconstruct the accepted source before reusing the cooked assets.
        if k=='WayfarerRuntime/Public/WayfarerSession.h' and h==DELTA['crossing475'][k]:
            from frontier.pair418 import DECL
            data=(player/'selection'/Path(k).name).read_bytes()
            local=(b'    void StageLocalFlight(const FWayfarerFlightSnapshot& Sample);\n'
                   b'    bool FinishLocalFlight();\n')
            clear=b'void DiscardPilot(){LocalFlightPending=false;'
            pending=b'    bool LocalFlightPending=false;\n'
            require(hashlib.sha256(data).hexdigest()==h and all(data.count(p)==1 for p in (local,clear,pending)),k)
            prior=data.replace(local,b'').replace(clear,b'void DiscardPilot(){').replace(pending,b'')
            require(hashlib.sha256(prior).hexdigest()==DELTA['crossing418'][k],k)
            member=DECL.encode('utf-8')
            require(prior.count(member)==1 and hashlib.sha256(prior.replace(member,b'')).hexdigest()==ref['inputs'][k]
                    =='1b2ac60f2766502e3dcb2089d82a206c4c63a8f83baf0ba75f47972bc885ed19',k)
            continue
        if k=='WayfarerRuntime/Public/WayfarerSaveStore.h' and h==DELTA['crossing475'][k]:
            data=(player/'selection'/Path(k).name).read_bytes()
            cache=b'    FString VerifiedPrimary,VerifiedRotation; // valid only for this store and this load\n'
            unpack=b'    static WFData::Map Unpack(const FString& Text);\n'
            attempt=b'bool Attempt(const WFData::Map& State,const FString& CheckedText);'
            require(hashlib.sha256(data).hexdigest()==h and all(data.count(p)==1 for p in (cache,unpack,attempt)),k)
            prior=data.replace(cache,b'').replace(unpack,b'').replace(attempt,b'bool Attempt(const WFData::Map& State);')
            require(hashlib.sha256(prior).hexdigest()==ref['inputs'][k]
                    =='a6550250cd806ba7fb16166276e0acc1e68910968760ff342d9574a5b932ea18',k)
            continue
        if k=='WayfarerRuntime/Public/WayfarerSession.h' and h==DELTA['crossing418'][k]:
            # Pure method, no data fields or reflected types. Everything else is the approved header.
            from frontier.pair418 import DECL
            data=(player/'selection'/Path(k).name).read_bytes()
            member=DECL.encode('utf-8')
            require(hashlib.sha256(data).hexdigest()==h and data.count(member)==1
                    and hashlib.sha256(data.replace(member,b'')).hexdigest()==ref['inputs'][k]
                    =='1b2ac60f2766502e3dcb2089d82a206c4c63a8f83baf0ba75f47972bc885ed19',k)
            continue
        if k=='WayfarerRuntime/Private/WayfarerShipyard463.inl' and h in (DELTA['crossing418'][k],DELTA['crossing419'][k],DELTA['crossing451'][k]):
            require(ref['inputs'][k]=='2e3fe0173f0dd0b41e487d635a90ced133f6709e3d413e4938e6ccd1c6be80db'
                    and digest(player/'selection'/Path(k).name)==h
                    and (player/'selection/WayfarerWorkbench298.inl').read_text('utf-8-sig').count('#include "WayfarerShipyard463.inl"')==1,k)
            continue
        if k=='WayfarerRuntime/Private/WayfarerCargoLabelPresentation.inl' and h==DELTA['crossing441'][k]:
            # T0034. Bind the single printed-label include to the complete reviewed bytes and its direct host.
            host=player/'selection/WayfarerCargoPresentation.cpp'
            key='WayfarerRuntime/Private/WayfarerCargoPresentation.cpp'
            require(ref['inputs'][k]=='86498e467b15ba6fb04dff957266f7372e0f2c906b3d63a1263b20a9b4454280'
                    and digest(player/'selection'/Path(k).name)==h
                    and digest(host)==build['inputs'][key]
                    and host.read_text('utf-8-sig').count('#include "WayfarerCargoLabelPresentation.inl"')==1,k)
            continue
        if k=='WayfarerRuntime/Public/WayfarerGameplay.h' and h==DELTA['crossing458'][k]:
            # Two non-reflected, non-virtual member functions only. No field or asset change.
            header=(player/'selection'/Path(k).name).read_bytes()
            methods=b'    bool MenuArrival458() const;\n    FString ArrivalStatus458() const;\n'
            require(header.count(methods)==1 and hashlib.sha256(header).hexdigest()==h
                    and hashlib.sha256(header.replace(methods,b'')).hexdigest()==ref['inputs'][k]
                    =='b0d6b816232501c5772976f66244e9bd706bbe833b5114c40bcc54a504dc20c8',k)
            continue
        if k=='WayfarerRuntime/Public/WayfarerEconomy.h' and h==DELTA['crossing444'][k]:
            # T0049. Only the plain C++ price and notices of ZGAssay. No UHT or cooked data.
            # With the ore section of 299 put back, the whole header must be the one verified for 372.
            header=(player/'selection'/Path(k).name).read_bytes()
            old=(OUT/'crossing299-play'/'selection'/Path(k).name).read_bytes()
            fence=b'#ifndef ZG_ASSAY_1\n'
            require(hashlib.sha256(old).hexdigest()==ref['inputs'][k]=='0110f24e1eff102e2de60c55fef6c9baed5bbe932e69cd79b27d09df0551e964' and hashlib.sha256(header).hexdigest()==h
                    and old.count(fence)==header.count(fence)==1,k)
            section=lambda raw:raw.split(fence)[1].split(b'#endif',1)[0]
            require(header.count(section(header))==1 and hashlib.sha256(header.replace(section(header),section(old))).hexdigest()
                    =='4a4f8d79deba478b26c9757932e0c28866c9907e7065296d55145b6cc556f179',k)
            continue
        if k=='WayfarerRuntime/Public/WayfarerWorld.h' and h=='333d3c8be4bccace5537dca2a2b051bd08c5efbcbe8b5551ef58132def2b32c6':
            # T0099. One defaulted argument on a non-reflected native method. No new state.
            header=(player/'selection'/Path(k).name).read_bytes()
            arg=b',bool ExitSoil=false'
            require(header.count(arg)==1 and b'const FQuat* ToRotation=nullptr'+arg+b') const;' in header
                    and hashlib.sha256(header).hexdigest()==h
                    and hashlib.sha256(header.replace(arg,b'')).hexdigest()==ref['inputs'][k]
                    =='b5aec2b1eea455ccfd939806bd041d4a59c52d23444545d91baf529eb9476b30',k)
            continue
        if k in HUD305:
            include='#include "'+Path(k).name+'"'
            host=player/'selection/WayfarerClientHUD.cpp'
            require(h in (HUD305[k],DELTA['crossing306'][k],DELTA['crossing310'][k],DELTA['crossing313'][k],DELTA['crossing314'][k],DELTA['crossing315'][k],DELTA['crossing316'][k],DELTA['crossing330'][k],DELTA['crossing333'][k],DELTA['crossing334'][k],DELTA['crossing343'][k],DELTA['crossing344'][k],DELTA['crossing345'][k],DELTA['crossing346'][k],DELTA['crossing347'][k],DELTA['crossing348'][k],DELTA['crossing349'][k],DELTA['crossing350'][k],DELTA['crossing354'][k],DELTA['crossing355'][k],DELTA['crossing356'][k],DELTA['crossing360'][k],DELTA['crossing361'][k],DELTA['crossing362'][k],DELTA['crossing363'][k],DELTA['crossing364'][k],DELTA['crossing365'][k],DELTA['crossing366'][k],DELTA['crossing367'][k],DELTA['crossing368'][k],DELTA['crossing371'][k],DELTA['crossing372'][k],DELTA['crossing373'][k],DELTA['crossing374'][k],DELTA['crossing376'][k],DELTA['crossing383'][k],DELTA['crossing384'][k],DELTA['crossing385'][k],DELTA['crossing387'][k],DELTA['crossing389'][k],DELTA['crossing390'][k],DELTA['crossing391'][k],DELTA['crossing392'][k],DELTA['crossing393'][k],DELTA['crossing394'][k],DELTA['crossing395'][k],DELTA['crossing396'][k],DELTA['crossing399'][k],DELTA['crossing400'][k],DELTA['crossing411'][k],DELTA['crossing420'][k],DELTA['crossing421'][k],DELTA['crossing422'][k],DELTA['crossing423'][k],DELTA['crossing424'][k],DELTA['crossing425'][k],DELTA['crossing426'][k],DELTA['crossing427'][k],DELTA['crossing428'][k],DELTA['crossing429'][k],DELTA['crossing430'][k],DELTA['crossing431'][k],DELTA['crossing432'][k],DELTA['crossing433'][k],DELTA['crossing434'][k],DELTA['crossing435'][k],DELTA['crossing436'][k],DELTA['crossing437'][k],DELTA['crossing438'][k],DELTA['crossing439'][k],DELTA['crossing441'][k],DELTA['crossing442'][k],DELTA['crossing443'][k],DELTA['crossing444'][k],DELTA['crossing445'][k],DELTA['crossing446'][k],DELTA['crossing448'][k],DELTA['crossing450'][k],DELTA['crossing451'][k],DELTA['crossing460'][k],DELTA['crossing465'][k],
                          DELTA['crossing473'][k]) and host.read_text('utf-8-sig').count(include)==1 and
                    digest(player/'selection'/Path(k).name)==h and ref['inputs'][k]!=h,k)
            continue
        require(Path(k).parent.as_posix()=='WayfarerRuntime/Private' and k.endswith('.cpp')
                and digest(player/'selection'/Path(k).name)==h and ref['inputs'][k]!=h,k)
    return sorted(delta)

def verify_baseline():
    for k,h in LOCK.items():require(digest(OUT/k)==h,'unexpected baseline '+k)
    edition.validate(BASE,'piers299-e0130a')
    installed=load(OUT/'crossing299-play/installed.json')
    old=load(REL/(BASE+'-staged.json'))
    ref=load(OUT/'crossing299-play/inputs.json')
    root,listing=certified(BASE,ref)
    require(inventory(root)==listing==installed['mounts'] and ref['gameSourceHash']==installed['source'],'299 package changed')
    require(all(installed['files']['Windows/'+k]==h for k,h in listing.items()),'installed file mismatch')
    origin=load(REL/(COOK+'-staged.json'))
    croot,cfiles=certified(COOK,load(OUT/(COOK+'-play/inputs.json')))
    require(old['inheritedCook']['version']==COOK and old['inheritedCook']['receipt']==digest(REL/(COOK+'-staged.json'))
            and inventory(croot)==cfiles and {**cfiles,EXE:ref['exe']}==listing,'cook lineage mismatch')
    dep={k:v for k,v in old['inputs'].items() if k!='player'}
    require(origin['inputs']=={**dep,'player':origin['inputs']['player']},'content receipts differ')
    require(digest(REL/'native.json')==dep['native'],'unrecognized native receipt')
    native=load(REL/'native.json')
    recipe=load(REL/'recipes.json')
    require(native['engine']==ref['engine'] and native['recipes']==author59.sig(recipe['lots'])
            and set(native['assets'])==set(author59.mounted()),'native recipe inventory')
    require(old['raw']==origin['raw']==author59.data_files(),'data source mismatch')
    loose={k:hashlib.sha256(data).hexdigest() for k,data in resources(ref['returnLight']).items()}
    require(loose==dep['loose'] and all(listing[k]==h for k,h in loose.items()),'loose file drift')
    require(package_map59.verify(root)==old['assets']==origin['assets'],'package index changed')
    return old,ref,root,listing,dep

def stage(tag):
    if not __debug__:raise RuntimeError('verification must be enabled')
    require(tag in DELTA,'not authorized for a binary-only build')
    # This path exclusively hashes an already cooked package and stages files.
    # Use the existing 4 GiB hard-capped asset worker and the same system
    # margins/exclusive work lane. Never cook, compile or launch UE in this job.
    from project59 import ordinary
    from Workflow.resource_budget import K, limit_texture_tree, NEED
    from contextlib import ExitStack
    ordinary()
    with acceptance_session(),reserve('texture',timeout=600),ExitStack() as scope:
        require(NEED['texture']==4,'asset job memory budget changed')
        job=limit_texture_tree()
        scope.callback(K.CloseHandle,job)
        ordinary()
        old,ref,root,listing,dep=verify_baseline()
        player=OUT/(tag+'-play')
        build=proven(tag,False)
        binary=player/Path(EXE).name
        require(digest(binary)==build['exe'],'binary mismatch')
        changes=verify_delta(tag,player,ref,build)
        dst=location(tag)
        record=REL/(tag+'-staged.json')
        fresh=dict(old,version=tag,root=str(dst),source=build['gameSourceHash'],
                   inputs=dict(dep,player=digest(player/'inputs.json')),hashes={**listing,EXE:build['exe']},
                   bytes=old['bytes']-(root/EXE).stat().st_size+binary.stat().st_size,
                   inheritedCook=dict(version=BASE,receipt=digest(REL/(BASE+'-staged.json')),codeChanges=changes),
                   packagedOnly=dict(locked=LOCK,originalCook=COOK,editorKitRevalidated=False))
        if dst.exists():
            require(load(record)==fresh and inventory(dst)==fresh['hashes'],'new iteration required')
        else:
            require(dst.resolve()==dst and not record.exists(),'target conflict')
            dst.parent.mkdir(exist_ok=True,parents=True)
            with TemporaryDirectory(dir=dst.parent,prefix='patch-') as tmp:
                single=Path(tmp)/'Windows'; single.mkdir()
                require(materialize(root,listing,single,binary,build['exe'])==fresh['hashes'],'incorrect assets')
                ordinary()
                single.rename(dst)
            store(record,fresh)
        certified(tag,build)
        print('file stage, 4 GiB job ceiling, unchanged system margins')
        print('verified packaged content',len(listing)-1,old['assets']['files'],'only binary changed',tag,digest(record))

if __name__=='__main__':stage(*sys.argv[1:])
