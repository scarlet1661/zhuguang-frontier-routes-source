import round1030, json, shutil
def plan(step,names,camera,out):
    take=step.split("-")[0]
    if take.startswith(("doors","trace","walk")):return round1030.plan(step,names,camera,out)
    original=camera.frames
    names=round1030.plan("fit",names,camera,out)
    views={
       "meal-oblique":([141,178,151],[241,287,122],53),
       "meal-empty":([239,158,128],[242,288,124],54),
       "meal-loaded":([239,158,128],[242,288,124],54),
       "sink-detail":([41,-123,154],[-42,-228,115],69),
       "load-near":([-491,112,173],[-428,192,95],52),
       "meal-under":([213,196,94],[243,288,109],57),
       "galley-front":([-60,-90,141],[-67,-210,116],88),
       "load-seated":([-425,106,124],[-428,215,95],41)}
    camera.JOINTS.update(views)
    states={"meal-empty":False,"meal-loaded":True,"load-near":True,"load-seated":True}
    frames=camera.frames
    camera.frames=lambda keys:[dict(v,testLoad=states[v["name"]]) if v["name"] in states else v for v in frames(keys)]
    if take.startswith("trim"):
        camera.JOINTS.update({"board-check":([-44,-193,176],[-47,-233,108],58),"glass-check":([238,201,121],[242,286,108],50)})
        return ["hab-80-port","hab-250-starboard","mess-seat","meal-oblique","sink-detail","galley-front","board-check","glass-check","meal-empty","meal-loaded","unloaded-port"]
    if take.startswith("partial"):
        levels={f"partial{v}":v for v in range(9)}
        for key in levels:camera.JOINTS[key]=camera.JOINTS["hold-500-port"]
        camera.frames=lambda keys:[dict(v,testLoad=True,singleBay=levels[v["name"]]) for v in original(keys)]
        return list(levels)
    if take.startswith(("probe","utensil","cookmap")):
        src=out.parents[2].parent/"交付包/Antigravity-逐光美术/K01-HAB-LOADED-MESH-PROBE/query_full_115_plus_spares.json"
        query=json.loads(src.read_bytes())
        query.update(readback=True,partIds=["part_%05d"%i for i in range(160,201)],cabinComponents=[],maxVerticesPerMesh=240000)
        if take in ('probe42','probe43'):query['partIds']=['part_00180']
        if take=='probe54':query['partIds']=['part_%05d'%i for i in (181,1362,1363,1364)]
        if take=='probeside':
            query['partIds']=['part_%05d'%i for i in [*range(2590,2614),*range(2651,2654)]]
            query['cabinComponents']=['C02ScreenDrawer','C02DrawerRails','C02FlexLower','C02FlexTurn','C02FlexUpper']
        if take=='probe79':
            query['partIds']=['part_%05d'%i for i in (151,152,153,154,155,156,157,
                *range(1090,1152),2239,2291,2295,2436,2439,2474,2484,2488,2638)]
        if take=='probe37':
            query['partIds']=['part_%05d'%i for i in [*range(1003,1045),*range(2300,2304),*range(2321,2325),*range(2332,2351),*range(2428,2442),*range(2582,2587),*range(2644,2664),1117,1121,2253]]
        if take=='utensil':
            query["partIds"]=["part_%05d"%i for i in [167,172,177,178,179,198,199,200,*range(1325,1356),*range(1400,1418)]]
        if take=='cookmap':
            query['partIds']=['part_%05d'%i for i in [*range(145,180),*range(1310,1360),*range(1398,1419)]]
        if take=='cookmap2':
            query['partIds']=['part_%05d'%i for i in [*range(1364,1399),*range(1418,1479),*range(1300,1310),*range(1358,1364)]]
        write=camera.helm.write
        def fixture(p,v):
            if p.name=="helm-views.json":write(p.with_name("hab-mesh-probe-query.json"),query)
            write(p,v)
        camera.helm.write=fixture
        observe=camera.helm.observe
        def save_probe(exe,height,views,port):
            observe(exe,height,views,port)
            files=list((camera.helm.CLIENT/"WayfarerCandidate/Automation/Verification").glob("save_package_*/hab-mesh-probe-output.json"))
            assert len(files)==1,files
            shutil.copyfile(files[0],out/step/"geometry.json")
        camera.helm.observe=save_probe
        return ["mess-seat"]+list(views)
    if take.startswith("draft"):return ["mess-seat","hab-250-starboard","hab-80-port","loaded-starboard"]+list(views)
    return [k for k in names if not k.startswith(("empty-","loaded-","unloaded-"))]+[k for k in views if k not in states]+list(states)+[k for k in names if k.startswith(("empty-","loaded-","unloaded-"))]
