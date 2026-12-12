"""Independent offscreen galley round. Use identical optics in the reference and candidate."""
from round1031 import plan as previous

def plan(step,names,camera,out):
    if step.startswith('joint83'):
        from pathlib import Path
        import json
        area=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h24-loaded-metal-seats'
        angles=json.loads((area/'cameras.json').read_bytes())['frames']
        camera.JOINTS.update({k:(v['eye'],v['aim'],v['fov']) for k,v in angles.items()})
        return list(angles)
    if step.startswith('field82'):
        from bounce1082 import shots
        return shots(camera)
    if step.startswith('passage81'):
        samples={}
        for camera_id,origin,target,fov in [
            ('outer',[-29,616,151],[0,333,142],73),
            ('outside-jamb',[88,479,168],[-83,335,145],55),
            ('seal',[-181,119,161],[-48,337,141],54),
            ('centre',[5,104,159],[0,412,125],82)]:
            for label,t in [('shut',0.),('half',.5),('shoulder',.84),('open',1.)]:
                tag=camera_id+'-'+label
                camera.JOINTS[tag]=(origin,target,fov)
                samples[tag]=t
        frames=camera.frames
        camera.frames=lambda keys:[dict(v,leafOpen=samples[v['name']]) for v in frames(keys)]
        return list(samples)
    if step.startswith('probe79-'):
        previous(step,names,camera,out)
        return ['airlock-in']
    if step.startswith(('berth78','iris79')):
        if step.startswith('berth78'):
            from pathlib import Path
            import json
            lib=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h22-tailored-berth'
            angles=json.loads((lib/'cameras.json').read_bytes())['frames']
            views={n:(v['eye'],v['aim'],v['fov']) for n,v in angles.items()}
            views.update({'normal-berth':([220,-91,166.15],[180,-294,119],82),
                          'textile-profile':([138,-188,172],[190,-305,173],55)})
        else:
            views={'aisle':([17,66,166.15],[0,327,142],82),
                   'close':([53,246,166.15],[45,327,157],38),
                   'grazing':([-45,235,172],[43,327,156],37),
                   'pull':([58,238,128],[0,327,112],41),
                   'pair':([0,155,166.15],[0,327,149],68),
                   'tangent':([109,264,164],[45,327,160],37),
                   'flat-plate':([35,242,135],[86,327,131],45),
                   'doorway':([-148,30,166.15],[14,302,135],76)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith(('voyage76','walk76','turn76')):
        import route1076
        return route1076.plan(step,camera)
    if step.startswith('travel86'):
        # Off-axis verification of real button travel; avoid changing the physical switch to suit the lens.
        import keyshots1074
        keyshots1074.plan(camera)
        targets=['cap-up','cap-down','cap-back','cap-off']
        for k in targets:camera.JOINTS[k]=([180,245,112],[217.45,281.964,103.9665],23)
        return targets
    if step.startswith('keys74'):
        import keyshots1074
        return keyshots1074.plan(camera)
    if step.startswith('return75'):
        from bounce1075 import shots
        return shots(step,camera,out)
    if step.startswith('entry72-'):
        views={
            'return-aisle':([12,143,162],[0,295,238],80),
            'entry-context':([0,164,162],[0,249,250],70),
            'alcove-up':([0,268,165],[0,284,276],86),
            'detector-near':([-38,262,240],[-60,283,274],26),
            'nozzle-near':([38,262,240],[60,283,273.5],24),
        }
        for side,sign in (('port',-1),('starboard',1)):
            views['pocket-'+side]=([90*sign,270,224],[118*sign,308,274.5],30)
            views['standing-'+side]=([55*sign,240,172],[117*sign,309,272],36)
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('lock70rear-'):
        # Both forks open toward the table. The broad side of each lug hides the rod eye from the aisle.
        views={'aft-throat':([214,176,34],[209.4,158.15,26.3],40),
               'forward-throat':([241.5,176,34],[246.6,158.15,26.3],40)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('chair70-'):
        views={
            'approach':([122,65,160],[232,185,67],70),
            'socket':([201,135,21],[215,185,43],53),
            'aft-lock':([193,160,31],[209.4,158.4,26.5],32),
            'forward-lock':([261,163,31],[246.6,158.4,26.5],32),
        }
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith(('alcove69-','alcove69return-')):
        frames={
            'entry-context':([0,164,162],[0,249,250],70),
            'alcove-up':([0,268,165],[0,284,276],86),
            'detector-near':([-38,262,240],[-60,283,274],26),
            'nozzle-near':([38,262,240],[60,283,273.5],24),
            'closure-corner':([-88,272,236],[-122,244,275.5],34),
        }
        camera.JOINTS.update(frames)
        return list(frames)
    if step.startswith('flange67-'):
        camera.JOINTS.update({
            'oblique-on':([143,-69,167],[100,-140,253],26),
            'service-on':([105,-126,192],[100,-140,253],24),
            'entry-opposite':([-37,214,185],[-66,252,256],29),
            'entry-context':([0,164,162],[0,249,250],70),
        })
        return ['oblique-on','service-on','entry-opposite','entry-context']
    if step.startswith(('strip65-','strip65bounce-')):
        camera.JOINTS.update({
            'passage':([342,30,158],[-40,-30,233],83),
            'forward-channel':([277,19,167],[311,62,249],45),
            'aft-channel':([14,-3,162],[37,-62,249],48),
            'airlock-lamp':([35,197,166],[-32,253,256],56),
            'entry-fixing':([37,214,185],[66,252,256],29),
        })
        return ['passage','forward-channel','aft-channel','airlock-lamp','entry-fixing']
    if step.startswith('bedfoot62-'):
        camera.JOINTS.update({
            'hem-low':([173,-133,103],[200,-216,85],51),
            'pillow':([125,-118,152],[479,-571,38],72),
            'berth':([204,-52,154],[254,-597,64],80),
        })
        return ['hem-low','pillow','berth']
    if step.startswith(('galley63-', 'galley66-')):
        import json
        from galley1063 import AUTHOR, R2
        revised = step.startswith('galley66-')
        frames=json.loads(((R2 if revised else AUTHOR)/'cameras.json').read_bytes())['frames']
        views=('aisle-galley','door-front','door-graze-a','basin-a','table-a')
        if revised:
            views=('cabinet-a', 'door-graze-a', 'door-detail-a', 'table-a', 'mug-a')
        for key in views:
            row=frames[key]
            camera.JOINTS[key]=(row['eye'],row['aim'],row['fov'])
        return list(views)
    if step.startswith(('spill61off-','spill61c-','spill61d-','spill61e-','spill61f-','spill65base-','spill65trial-','spill70base-','spill70trial-')):
        camera.JOINTS.update({
            'cargo-bulkhead':([-260,-45,160],[-160,-95,172],70),
            'helm-bulkhead':([504,-80,158],[424,-135,178],70),
            'airlock':([46,368,160],[75,449,158],77),
            'counter-under':([39,-94,72],[-56,-234,82],67),
            'behind-table':([199,94,132],[232,262,98],70),
            'bunk-pillow':([245,-51,148],[296,-245,112],60),
        })
        views=['cargo-bulkhead','helm-bulkhead','airlock','counter-under','behind-table','bunk-pillow']
        if step.startswith('spill70'):
            camera.JOINTS.update({'work':([45,-63,165],[-72,-248,130],66),'wide':([342,30,158],[-40,-30,233],83)})
            views.extend(['work','wide'])
        return views
    if step.startswith(('lamp59-','lamp60control-','lamp60-','lamp61a-','lamp61b-','lamp61c-','lamp61d-','lamp61e-','optic64')):
        cameras={'wide':([342,30,158],[-40,-30,233],83),
                 'down':([100,-95,168],[100,-140,254],20),
                 'work':([45,-63,165],[-72,-248,130],66)}
        if step.startswith('optic64'):
            cameras['oblique']=([143,-69,167],[100,-140,253],26)
            cameras['service']=([105,-126,192],[100,-140,253],24)
        views={n+'-'+mode:v for n,v in cameras.items()
               for mode in (['on','off'] if step.startswith('optic64') and n in ('service','down') else
                            ['on'] if step.startswith('optic64') else ['on','off','restore'])}
        camera.JOINTS.update(views)
        frames=camera.frames
        def lighting(keys):
            return [dict(row,opticsLamp='near-off' if row['name'].endswith('-off') else 'on') for row in frames(keys)]
        camera.frames=lighting
        return list(views)
    if step.startswith(('optics57-','optics57in-')):
        import json,math
        pkg=out.parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h20-ceiling-optics'
        views=json.loads((pkg/'cameras.json').read_bytes())['frames']
        if step.startswith('optics57in-'):
            views={'from-helm-in':views['from-helm-in']}
        else:
            # Keep the original client shot reproducible. The author also supplied a second eye inside the closed door.
            views.pop('from-helm-in',None)
            views['from-helm']=dict(eye=[485,-18,162],pitch=-6.221127,yaw=-175.577928,fov=88)
        for name,v in views.items():
            eye=v['eye']
            aim=v.get('aim')
            if aim is None:
                pitch,yaw=map(math.radians,(v['pitch'],v['yaw']))
                direction=(math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),math.sin(pitch))
                aim=[e+100*d for e,d in zip(eye,direction)]
            camera.JOINTS[name]=(eye,aim,v['fov'])
        if step.startswith('optics57in-'):
            return ['from-helm-in']
        return ['overhead','from-helm','from-hold','trough-up','trough-end','downlight','feed','cove-port',
                'entry-light','raceway-joint','raceway-forward','vestibule']
    if step.startswith(('drape55-','drape55b-')):
        # Include both an aisle eye point and the same close-up used for the previous video.
        optics={'aisle':([219,-75,158],[315,-177,139],66),'hem':([219,-75,128],[316,-174,120],46)}
        ticks=(0,12,28,38,50,76,96,112,132,152,184,240,420)
        views={f'{name}-{n:03d}':v for name,v in optics.items() for n in ticks}
        camera.JOINTS.update(views)
        base_frames=camera.frames
        def drape_frames(keys):
            return [dict(row,fabricFrame=int(row['name'][-3:]),testLoad=True) for row in base_frames(keys)]
        camera.frames=drape_frames
        return list(views)
    if step.startswith('rail53-'):
        views={
            'rail':([123,-167,121],[27,-255,76],39),
            'selvedge':([80,-219,78],[27,-256,84],46),
            'bar':([64,-258,121],[27,-256,90],59),
            'towel-hem':([88,-272,54],[27,-256,54],44),
            'edge':([56,-288,105],[27,-257,88],48),
            'pantry':([112,-185,158],[25,-254,95],59),
            'top':([37,-223,113],[27,-253,90],36)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('sway53-'):
        ticks=list(range(0,242,2))+[420]
        views={f'pleats-{n:03}':([219,-75,128],[316,-174,120],46) for n in ticks}
        camera.JOINTS.update(views)
        make=camera.frames
        def pleats(keys):
            rows=make(keys)
            for row in rows:
                row.update(fabricFrame=int(row['name'][-3:]),testLoad=True)
            return rows
        camera.frames=pleats
        return list(views)
    if step.startswith('reading52-'):
        views={
            'aisle-standing':([286,-190,162],[322,-284,118],30),
            'cradle-close':([298,-246,140],[320,-285,118],52),
            'shelf-player':([268,-112,158],[321,-284,119],61),
            'back':([381,-206,154],[319,-285,117],49),
            'pillow':([245,-205,99],[320,-282,116],59),
            'binder':([339,-254,133],[322,-284,119],48)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('sit51'):
        views={}
        if step.startswith('sit51path-'):
            for t in sorted(set(range(0,162,2))|{97,220}):
                views[f'guest-{t:03}']=([228,102,168],[228,173,54],76)
        tests=() if views else (0,1,18,30,36,44,54,70,96,97,103,112,123,136,156,220)
        for t in tests:
            if t!=1:views['seam-%03d'%t]=([170,113,85],[222,162,50],43)
            if t in (1,36,96,112,136,220):
                views['side-%03d'%t]=([228,102,64],[228,173,52],42)
            if t in (1,18,36,54,96,97,112,123,136,220):
                views['guest-%03d'%t]=([228,102,168],[228,173,54],76)
        camera.JOINTS.update(views)
        make=camera.frames
        def seating(keys):
            shots=make(keys)
            for s in shots:
                key=s['name']
                s.update(chairTick=int(key[-3:]),guestView=key.startswith('guest-'))
            return shots
        camera.frames=seating
        return list(views)
    if step.startswith('chair50-'):
        views={
            'approach':([122,65,160],[232,185,67],70),
            'standing':([218,95,157],[228,175,52],61),
            'binding':([170,113,85],[222,162,50],43),
            'aisle':([177,71,54],[234,186,41],55),
            'eye':([155,158,23],[209,190,39],55),
            'inner':([310,143,25],[245,209,45],63),
            'socket':([201,135,21],[215,185,43],53)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith(('tour20D','bed62-')):
        # Restore the 18 original tour views using the recorded player angles.
        views={
            'from-helm':([485, -18, 162],[110, -47, 121],88),
            'from-hold':([-165, 14, 162],[235, 0, 133],86),
            'hab-fwd-look-aft':([540, 0, 165],[450, 0, 160],80),
            'hab-aft-look-fwd':([-200, 0, 165],[276, 0, 148],80),
            'port-wall':([72, 141, 164],[65, -253, 125],87),
            'starboard-wall':([136, -152, 164],[182, 245, 122],85),
            'berth':([204, -52, 154],[254, -597, 64],80),
            'pillow':([125, -118, 152],[479, -571, 38],72),
            'dining':([125, 42, 160],[226, 255, 120],74),
            'seated':([236, 149, 127],[220, 288, 129],88),
            'table':([141, 178, 151],[241, 287, 111],65),
            'galley':([26, -9, 158],[-184, -614, 53],77),
            'entry':([365, 73, 162],[411, -282, 138],78),
            'overhead':([342, 30, 158],[23, -20, 221],83),
            'hab-250-port':([250, 30, 165],[194, -432, 116],80),
            'hab-250-starboard':([250, -30, 165],[194, 432, 116],80),
            'hab-80-starboard':([80, -30, 165],[24, 432, 116],80),
            'hab-m100-starboard':([-100, -30, 165],[-156, 432, 116],80),
        }
        camera.JOINTS.update(views)
        if step.startswith('bed62-'):
            return ['pillow','port-wall','berth','hab-250-port']
        return list(views)
    if step.startswith('fabric48'):
        assert '47CD48' in step
        fixture={}
        for tag,shot in [('hem',([242,-104,112],[317,-176,117],50)),('whole',([195,-47,155],[317,-176,158],62))]:
            for tick in [0,12,28,44,66,88,106,128,152,175,214,420]:
                key=f'{tag}-{tick:03d}'
                fixture[key]=tick
                camera.JOINTS[key]=shot
        if step.startswith('fabric48full'):
            for key in fixture:
                camera.JOINTS[key]=([219,-75,128],[316,-174,120],46) if key.startswith('hem') else ([164,-15,158],[318,-175,160],70)
        make=camera.frames
        def samples(keys):
            rows=make(keys)
            for row in rows:row.update(fabricFrame=fixture[row['name']],testLoad=True)
            return rows
        camera.frames=samples
        return list(fixture)
    if step.startswith('folds47-'):
        views={
            'rail':([123,-167,121],[27,-255,76],39),
            'selvedge':([80,-219,78],[27,-256,84],46),
            'bar':([64,-258,121],[27,-256,90],59),
            'towel-hem':([88,-272,54],[27,-256,54],44),
            'curtain':([223,-76,160],[314,-176,157],76),
            'gather':([299,-121,159],[318,-175,157],47),
            'hooks':([304,-123,197],[317,-177,231],53),
            'skirt':([213,-97,102],[313,-177,97],73),
            'reverse':([380,-55,160],[309,-175,164],82),
            'room':([40,-42,157],[237,-231,123],79)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('use45-'):
        views={
            'basin':([6,-193,162],[-29,-246,100],57),
            'tap-neck':([-3,-230,133],[-22,-288,109],48),
            'wipe':([-43,-168,126],[-62,-254,105],53),
            'handle':([-90,-138,165],[-72,-213,186],45),
            'lower-door':([18,-134,100],[-13,-209,60],52),
            'touch':([226,224,122],[218,282,104],40),
            'grip':([323,50,137],[398,106,106],43),
            'aft-grip':([-106,-70,126],[-183,-109,104],44),
            'crossing':([143,-35,144],[21,-4,1.9],69),
            'threshold':([172,4,58],[40,0,1.7],73),
            'from-door':([-124,6,161],[143,18,65],82)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('pass43-'):
        views={
            'fwd-foot':([320,22,90],[402,95,7],45),
            'hold-foot':([-116,-25,71],[-188,-99,8],46),
            'fwd-lintel':([270,42,161],[407,137,249],58),
            'aft-lintel':([-40,-32,162],[-189,-117,246],55),
            'channel':([298,-63,161],[103,-106,250],62),
            'opal':([103,4,160],[290,63,249],56),
            'threshold':([172,4,58],[40,0,1.7],73),
            'truss':([238,209,38],[186,291,56],70),
            'walk-in':([-141,-12,162],[402,5,193],88),
            'walk-back':([355,21,162],[-191,-10,183],88)}
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('meal42-'):
        camera.JOINTS.update({
            'breakfast':([220,169,130],[202,230,88],62),
            'dish':([195,179,120],[185,227,91],43),
            'lip':([213,170,108],[218,230,90],51),
            'support':([149,100,41],[224,186,50],65),
            'seat':([172,113,114],[221,177,52],53),
            'edge':([130,123,106],[172,220,89],42)})
        return ['breakfast','dish','lip','support','seat','edge']
    if step.startswith(('probe42-','probe43-','probe54-')):
        previous(step,names,camera,out)
        if step.startswith('probe54-'):
            camera.JOINTS.update({'bay54':([275,143,78],[353,245,41],69),'frame54':([215,133,51],[241,260,55],72)})
            return ['bay54','frame54','hab-250-starboard']
        return ['hab-250-starboard']
    if step.startswith('probeside-'):
        previous(step,names,camera,out)
        camera.JOINTS.update({
            'below':([-76,158,61],[-154,282,87],73),
            'monitor':([-38,253,150],[-146,252,157],80),
            'keeper':([355,55,165],[405,146,150],68),
            'hatch':([301,-64,159],[405,-140,171],73),
            'end':([300,133,154],[370,295,147],80),
            'toe':([270,-54,93],[376,-197,66],80)})
        return ['below','monitor','keeper','hatch','end','toe']
    if step.startswith('probe37-'):
        previous(step,names,camera,out)
        camera.JOINTS.update({
            'jamb':([258,-11,155],[401,-167,145],78),
            'toward-aft':([8,62,163],[-189,148,151],75),
            'stow':([-53,112,159],[-163,281,126],79),
            'table-edge':([189,122,156],[255,293,136],76),
            'doorstep':([27,161,139],[0,324,97],80)})
        return ['jamb','toward-aft','stow','table-edge','doorstep']
    if step.startswith('reach36-'):
        views={
            'threshold':([172,4,58],[40,0,1.7],73),
            'rack':([-64,128,154],[-191,185,140],59),
            'bracket':([-88,-56,114],[-189,-132,94],48),
            'foot':([228,48,87],[231,191,45],62),
            'curtain':([213,-97,102],[313,-177,97],73),
            'console':([209,154,133],[240,286,146],53)}
        if 'Hab14F18' in step or 'Hab14E-' in step or 'Hab14F-' in step or '-H08R3D-' in step:
            views['truss']=([238,209,38],[186,291,56],70)
            views['truss-right']=([225,213,40],[274,291,55],70)
        camera.JOINTS.update(views)
        return list(views)
    if step.startswith('doors36-'):
        import round1030
        return round1030.plan(step,names,camera,out)
    if step.startswith(('appliance','doors8','controls8')):
        from round1034 import plan as galley
        keys=galley(step,names,camera,out)
        if step.startswith('controls886'):
            # The fitted extinguisher stands in the old cold-side camera.
            camera.JOINTS['cold-side']=([-121,-105,128],[-172,-222,97],63)
        return keys
    if step.startswith('cookmap'):
        previous(step,names,camera,out)
        camera.JOINTS['galley-body']=([-65,-56,82],[-82,-206,74],85)
        return ['galley-body','galley-front']
    if step.startswith("clearances"):
        camera.JOINTS.update({
          'spout-down':([-30,-242,152],[-31,-264,105],80),
          'wall-gap':([-53,-287,142],[-103,-290,122],62),
          'handle-gap':([-82,-219,150],[-115,-244,118],79)})
        return ['spout-down','wall-gap','handle-gap']
    if step.startswith("fitting"):
        camera.JOINTS.update({
          'grip-above':([-111,-171,161],[-108,-230,116],58),
          'valve-side':([19,-240,125],[-21,-288,115],44),
          'hang-detail':([-84,-245,131],[-92,-299,130],49),
          'lid-detail':([-89,-185,146],[-124,-225,120],42),
          'aerator':([-61,-230,114],[-32.59,-260.5,131],39),
          'shelf':([-74,-217,147],[-119,-272,125],55)})
        return ['grip-above','valve-side','hang-detail','lid-detail','aerator','shelf']
    if step.startswith("utensil"):
        previous(step,names,camera,out)
    else:
        previous("trim",names,camera,out)
    camera.JOINTS.update({"rail-front":([116,-194,121],[24,-253,78],51),"rail-end":([60,-161,98],[26,-261,79],45),"bowl":([6,-193,162],[-29,-246,100],57),"enamel":([13,-104,164],[-68,-215,185],68)})
    actions={"dial-home":(257.5,0,4),"dial-page":(257.5,1,14),
             "dial-gap":(263.2,1,-1),"dial-dim":(268.9,-1,13),
             "dial-night":(268.9,-1,12),"dial-up":(268.9,1,13),
             "dial-full":(268.9,1,14),"dial-reset":(257.5,-1,4)}
    for k,(x,*_) in actions.items():camera.JOINTS[k]=([242,180,131],[x,280.81,104.11],71)
    frames=camera.frames
    def tagged(keys):
        data=frames(keys)
        for frame in data:
            if frame["name"] in actions:
                x,step,result=actions[frame["name"]]
                frame["testLoad"]=True
                if step:frame.update(wheelStep=step,wheelResult=result)
        return data
    camera.frames=tagged
    if step.startswith("utensil"):
        camera.JOINTS.update({
          "tap":([25,-179,143],[-24,-277,126],47),
          "spout":([-58,-193,114],[-27,-265,133],42),
          "saucepan":([-54,-146,144],[-115,-229,118],49),
          "utensils":([-54,-190,131],[-77,-294,131],52),
          "canisters":([-59,-182,131],[-118,-275,123],44),
          "rack":([-53,-174,141],[-24,-246,107],49),
          "galley-left":([-135,-152,148],[-35,-283,122],57)})
        return ['hab-80-port','galley-front','sink-detail','tap','spout','saucepan','utensils','canisters','rack','galley-left','bowl','pilot-workspace-clean']
    if step.startswith("joints"):
        checks={"valance":([-116,-159,170],[-123,-226,219],54),
                "soap-end":([-88,-208,149],[6,-300,133],51),
                "soap-under":([-56,-182,129],[0,-298,144],55),
                "collector":([-65,-160,214],[-65,-240,243],67),
                "pan-side":([-29,-153,164],[-94,-267,120],47)}
        camera.JOINTS.update(checks)
        return list(checks)
    if step.startswith("rake"):
        details={"hood-rise":([39,-163,182],[-50,-230,235],69),
                 "hood-sole":([-117,-154,181],[-63,-231,240],69)}
        for j in range(9):
            details["sway%d"%j]=([13-j*1.75,-177,161],[-30,-246,103],56)
        camera.JOINTS.update(details)
        return list(details)
    if step.startswith("controls"):return list(actions)
    if step.startswith("detail"):return ["rail-front","rail-end","bowl","enamel","sink-detail","hab-80-port","galley-front","hab-ceiling"]
    if step.startswith("trim"):return ["hab-80-port","rail-front","rail-end","bowl","enamel","sink-detail","hab-ceiling","galley-front","hab-250-starboard","mess-seat","pilot-workspace-clean"]
    return ["hab-80-port","rail-front","rail-end","bowl","enamel","sink-detail","hab-ceiling","galley-front","hab-250-starboard","mess-seat","pilot-workspace-clean","hab-fwd-look-aft","hab-aft-look-fwd"]+list(actions)
