"""Reconcile every sampled moment of the ordinary starter and greenhouse trips.
The three ledgers use different commit instants. A fork may be underneath a
parcel while it still belongs to the slot. Do not count that parcel twice.
"""
from isolate import OUT,load,store,digest
import sys,math,itertools

JOBS={
    "relay":[("haven","relay",[8,4,0,0,0],1130)],
    "meadow":[("haven","meadow",[8,0,0,0,0],1030),("meadow","haven",[8,0,0,0,0],910)]}
EMPTY=[0]*5

def require(expr,msg):
    if not expr:raise ValueError(msg)

def flow(rows,route):
    jobs=JOBS[route]
    size=len(rows)
    require(size>1 and rows[0]["credits"]==0 and rows[0]["slot"]==EMPTY,"empty start")
    require(not rows[0]["busy"] and not rows[-1]["busy"] and rows[-1]["slot"]==EMPTY,"outside activity")
    windows=[]
    running=False
    pay=[]
    for i,x in enumerate(rows):
        require(all(type(x[k]) is bool for k in ("busy","sending","returning","carrying","freight")),"bad signal")
        for k in ("slot","stock"):
            require(len(x[k])==5 and all(type(v) is int and 0<=v<=8 for v in x[k]),f"{i}: {k}")
        require(all(type(x[k]) is int and x[k]>=0 for k in ("credits","truckUnits","pending","transfers")),f"{i}: counts")
        require(math.isfinite(x["time"]) and (i==0 or rows[i-1]["time"]<=x["time"]),f"{i}: time")
        # "carrying" denotes fork engagement, "freight" the actual visible load.
        # During the grip dwell the forks enter the slot before the parcel leaves it.
        # A single pump cradle is 4 U. Count its units once, not one unit per case.
        byslot=[0]*5
        for k,quantity,*anchor in x["cases"]:
            require(type(k) is int and 0<=k<5 and quantity in (1,4) and len(anchor)==3,f"{i}: bad case")
            byslot[k]+=quantity
        require(byslot==x["slot"],f"{i}: visible cases")
        require(not x["freight"] or x["carrying"] and x["busy"] and x["truckUnits"]>0,f"{i}: visible unowned freight")
        if i and x["credits"]!=rows[i-1]["credits"]:
            pay.append([i,x["credits"]-rows[i-1]["credits"]])
        if running!=x["busy"]:
            if running:windows[-1].append(i)
            else:windows.append([i])
            running=x["busy"]
        if not running:
            require(not x["returning"] and not x["pending"] and not x["transfers"] and not x["carrying"],f"{i}: false idle")
    require(len(windows)==len(jobs)*2,"incomplete movements")
    require(pay==[[windows[j*2+1][0],v[3]] for j,v in enumerate(jobs)],"payment edge/duplicate")
    report=[]
    total=0
    for j,(src,dst,manifest,price) in enumerate(jobs):
        volume=sum(manifest)
        counts=[i for i,n in enumerate(manifest) if n]
        age=lambda i:round(rows[i]["time"]-rows[0]["time"],3)
        job=rows[windows[2*j][0]]["job"]
        for unloading in [False,True]:
            a,b=windows[j*2+int(unloading)]
            berth=dst if unloading else src
            start=manifest if unloading else EMPTY
            final=EMPTY if unloading else manifest
            require(rows[a]["slot"]==start and rows[a]["pending"]==volume and rows[a]["stock"]==EMPTY,"wrong initial")
            require(rows[b]["slot"]==final and rows[b]["stock"]==(manifest if unloading else EMPTY),"wrong final")
            require(rows[b]["dock"]==berth,"left before stowing")
            require(rows[a-1]["slot"]==start,"unexpected pre-transfer slot")
            if unloading:total+=price
            changes=[]
            stock=[]
            gaps=[]
            firstReturn=None
            heldAtRest=0
            maxStep=0
            for i in range(a,b+1):
                x=rows[i]
                require(x["job"]==job and x["sending"]==unloading and x["dock"]==berth and x["credits"]==total and
                    x["stage"]==("settled" if unloading else "rendezvous"),f"{i}: wrong activity")
                maxStep=max(maxStep,x["time"]-rows[i-1]["time"])
                on=x["slot"]
                off=x["stock"]
                pending=x["pending"]
                for k,vals,record in (("slot",on,changes),("stock",off,stock)):
                    for cell,val in enumerate(vals):
                        if i==a or val==rows[i-1][k][cell]:continue
                        require(val==(final if k=="slot" else manifest)[cell],f"{i}: incomplete write")
                        record.append((cell,i))
                if unloading:
                    require(sum(off)+pending==volume,f"{i}: missing warehouse units")
                    missing=pending-sum(on)
                    require(not any(h and t for h,t in zip(on,off)),f"{i}: duplicated cell")
                    require(missing>=0 and (missing==0 or x["carrying"] and missing==x["truckUnits"]),f"{i}: missing fork load")
                    require(missing==(x["truckUnits"] if x["freight"] else 0),f"{i}: visible load accounting")
                    if missing:gaps.append(i)
                else:
                    require(pending+sum(on)==volume and off==EMPTY,f"{i}: incoming allocation")
                    require(not x["freight"] or pending>=x["truckUnits"],f"{i}: overcount at pickup")
                if x["busy"] and x["returning"]:
                    require(pending==0,f"{i}: early return")
                    if firstReturn is None:firstReturn=i
                if firstReturn is not None and x["busy"]:
                    require(x["returning"],f"{i}: restarted")
                    if x["carrying"]:heldAtRest+=1
            require(firstReturn and b>firstReturn,"no return witness")
            require(maxStep<.5,"undersampled transfer")
            require([n for n,i in changes]==counts,"wrong ship slot order")
            require([n for n,i in stock]==(counts if unloading else []),"wrong warehouse order")
            forks=[]
            for _,group in itertools.groupby(enumerate(i for i in range(a,b) if rows[i]["freight"]),lambda t:t[1]-t[0]):
                ids=[i for _,i in group]
                forks.append((ids[0],ids[-1]))
            require(len(forks)==len(counts),"load pickup count")
            batches=[]
            for h,cell in enumerate(counts):
                first,last=forks[h]
                landed=stock[h][1] if unloading else changes[h][1]
                require(all(rows[t]["truckUnits"]==manifest[cell] for t in range(first,last+1)),"fork share")
                require(first<=changes[h][1]<=landed and last==landed-1,"hand-off timing")
                if unloading:require(all(t in gaps for t in range(changes[h][1],landed)) and changes[h][1]<landed,"in transit")
                batches.append(dict(units=manifest[cell],pickup=age(first),slotChange=age(changes[h][1]),landed=age(landed)))
            report.append(dict(job=job,port=berth,operation="receive" if unloading else "load",balance=total,
                fromStart=age(a),truckAtRest=age(b),duration=round(age(b)-age(a),3),atZeroWhileReturning=round(age(b)-age(firstReturn),3),
                forks=batches,paidToLastStore=(round(age(stock[-1][1])-age(a),3) if unloading else None),
                inTransitSamples=len(gaps),returnReleaseSamples=heldAtRest,largestSampleGap=round(maxStep,4),samples=b-a))
        require(all(rows[i]["slot"]==manifest for i in range(windows[j*2][1],windows[j*2+1][0])),"cargo lost underway")
    return dict(route=route,balance=total,changes=pay,windows=report,rows=size,activeSamples=sum(w["samples"] for w in report))

def negatives(rows,route):
    first=next(i for i,x in enumerate(rows) if x["busy"])
    carry=next(i for i,x in enumerate(rows) if x["busy"] and x["sending"] and x["pending"]>sum(x["slot"]))
    for i,k,val in [(first,"slot",[8,0,0,0,0]),(first,"credits",1130),(carry,"carrying",False),
                    (carry,"stock",[8,0,0,0,0]),(carry,"truckUnits",0),(carry,"returning",True),
                    (carry,"freight",False),(carry,"cases",[[0,1,0,0,0]]+rows[carry]["cases"])]:
        child=rows.copy()
        child[i]=dict(child[i],**{k:val})
        try:flow(child,route)
        except ValueError:continue
        raise AssertionError((i,k))
    for child in (rows[:carry+1],rows[:first+1]+rows[first+70:],rows[:first]+[dict(rows[first])]+rows[first+1:]):
        if len(child)==len(rows):child[first].pop("pending")
        try:flow(child,route)
        except (KeyError,ValueError):continue
        raise AssertionError("missing coverage")

def verify(run,route):
    r=OUT/'tests'/run
    assert r.resolve().parent==OUT/'tests' and load(r/'end.json')["exit"]==0
    f=r/"samples.json"
    rows=load(f)
    report=flow(rows,route)
    negatives(rows,route)
    report.update(source=digest(f),rejectProbes=11)
    p=r/'consignment.json'
    store(p,report)
    assert report==load(p)
    print(run,report['rows'],report['activeSamples'],report['balance'],[(w['duration'],w['atZeroWhileReturning'],w['returnReleaseSamples'])for w in report['windows']])
    return report
if __name__=="__main__":
    route,*tags=sys.argv[1:]
    for tag in tags:verify(tag,route)
