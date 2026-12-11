"""Fixed fixture. Drive actual motors through a complete out-and-back stroke."""
def plan(step,names,camera,out):
    active='-H08' in step
    table={
        "room":([-58,12,160],[-81,-230,112],72),
        "body":([-65,-56,82],[-82,-206,74],85),
        "hob":([-89,-166,151],[-117,-219,108],60),
        "fascia":([-103,-133,79],[-102,-197,77],65),
        "oven":([-100,-90,82],[-102,-211,45],58),
        "sink":([-12,-83,82],[-29,-237,60],64),
        "upper":([-58,-71,163],[-65,-235,185],74),
        "cold":([-240,-105,109],[-174,-219,100],57),
        "inside":([-98,-149,62],[-102,-231,48],51),
        "trap":([-32,-157,64],[-30,-256,59],62),
    }
    if step.startswith('appliancestroke'):
        # Only a start pulse and elapsed simulation ticks. Do not inject endpoint angles.
        table['right']=table['upper']
        clocks={}
        table['cold']=([-180,-109,111],[-171,-230,94],64)
        batch=[('cold',0),('oven',1)] if step.startswith('appliancestroke1') else [('sink',3),('upper',4),('right',5)]
        if step.startswith('appliancestrokecold'):batch=[('cold',0)]
        if step.startswith('appliancestrokecoat'):
            batch=[('upper',4)]
            if step.startswith('appliancestrokecoatrack'):
                table['upper']=([-105,-160,182],[-106,-236,172],43)
        for view,j in batch:
            for phase,pulse in [('out',1),('back',-1)]:
                prev=0
                times=(1,27,47,83) if step.startswith('appliancestrokecoat') else (5,14,27,39,47,56,67,74,83)
                for t in times:
                    tag=f'{view}-{phase}-{t:02d}'
                    camera.JOINTS[tag]=table[view]
                    clocks[tag]=(j,pulse if not prev else 0,t-prev)
                    prev=t
        make=camera.frames
        def timed(keys):
            data=make(keys)
            for row in data:
                j,pulse,delta=clocks[row['name']]
                row.update(leaf=j,leafPulse=pulse,leafTicks=delta,testLoad=True)
            return data
        camera.frames=timed
        return list(clocks)
    states={};knobs={}
    def key(k,view,idx=0,f=0):
        camera.JOINTS[k]=table[view]
        st=[0.]*6
        for j in (idx if isinstance(idx,list) else [idx]):
            if active or j<3:st[j]=f
        states[k]=st
    if step.startswith('appliancelamp'):
        for i,deg in enumerate([0,3,8,12,16,20,44,88,20,12,3,0]):
            key('cold%02d'%i,'cold',0,deg/88)
    elif step.startswith('appliancefit'):
        table.update({
            'liner':([-180,-109,111],[-171,-230,94],64),
            'high':([-174,-140,155],[-172,-221,120],66),
            'corner':([-154,-126,113],[-168,-211,95],68),
            'belt':([-56,-153,155],[-66,-214,156],59),
            'rail':([-83,-164,174],[-103,-223,184],65),
            'lug':([-103,-160,164],[-132,-226,174],65),
        })
        for item in ['liner','high','corner','belt','rail','lug']:
            for suffix,frac in [('back',0),('half',.5),('open',1)]:
                key(item+'-'+suffix,item,0 if item in ['liner','high','corner'] else (4 if frac==.5 else [4,5]),frac)
    elif step.startswith('controls8'):
        for name,x,inc,result in [('mode1',-119,1,10),('mode2',-119,1,20),('null',-102,1,-1),('heat1',-84.4,1,21),('heat2',-84.4,1,22),('heat3',-84.4,-1,21),('heat0',-84.4,-1,20),('back1',-119,-1,10),('back0',-119,-1,0)]:
            table[name]=([x,-119,86],[x,-193.98,80.3],34)
            key(name,name);knobs[name]=(inc,result)
        table.update({
            'chill':([-183,-112,117],[-172,-222,93],69),
            'hinge':([-76,-158,55],[-108,-195,22],78),
            'catch':([-84,-178,169],[-135,-210,181],67),
            'valve':([-59,-168,68],[-27,-268,63],57),
            'top':([-62,-115,157],[-62,-245,181],79),
        })
        key('cold-side','chill',0,1)
        key('open-oven-joint','hinge',1,1)
        key('left-hinge','catch',4,1)
        key('plumbing','valve',3,1)
        key('standing','top',[4,5],1)
        key('home','room')
        if '-H08R3' in step:
            for i,v in [(4,'upper'),(3,'sink')]:
                for a,f in [('crack',.025),('quarter',.25),('halfway',.5),('wide',1.),('closing',.5),('shut',0)]:
                    key(v+'-'+a,v,i,f)
    else:
        for v in ['room','body','hob','fascia','upper']:key(v,v)
        for view,idx in [('oven',1),('sink',3),('upper',4),('right',5),('cold',0)]:
            v='upper' if idx==5 else view
            key(view+'-half',v,idx,.5)
            key(view+'-open',v,idx,1.)
            if idx==1:key('inside','inside',1,1.)
            if idx==3:key('trap','trap',3,1.)
            if idx==5:key('both','upper',[4,5],1.)
            key(view+'-back',v)
        key('restored','body')
    original=camera.frames
    def tagged(keys):
        data=original(keys)
        for row in data:
            k=row['name']
            if k not in states:continue
            row.update(kitchen=states[k],testLoad=True)
            if k in knobs:row.update(knobStep=knobs[k][0],knobResult=knobs[k][1])
        return data
    camera.frames=tagged
    return list(states)
