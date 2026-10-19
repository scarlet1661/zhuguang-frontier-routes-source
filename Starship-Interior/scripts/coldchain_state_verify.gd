extends SceneTree
const Mission=preload("res://src/mission.gd")
const Cold=preload("res://src/cold_chain.gd")
const Economy=preload("res://src/economy.gd")
var checks: Array=[]
var failed:=false
var folder: String

func check(title: String, ok: bool) -> void:
	checks.append({"check":title,"passed":ok})
	failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func write(path: String, value: String) -> void:
	var f:=FileAccess.open(path,FileAccess.WRITE)
	f.store_string(value)
	f.close()

func tick(m: RefCounted, seconds: float) -> void:
	for i in int(seconds*4): m.advance_voyage(0.25)

func prepare(m: RefCounted, kind: String, plan: String) -> void:
	check("choose and accept "+kind,m.select_order(kind).ok and m.act("accept").ok)
	# Deterministic fixture only; production draws and saves a plan at acceptance.
	m.data.voyage.plan=plan
	m.data.voyage.trigger_at=14.0
	check("one click loads and prepares "+kind,m.act("load").ok and m.data.loaded==m.batch_count() and m.checks_complete() and m.data.stage=="rendezvous")
	check("no mandatory spare cost",not m.data.spare_issued and Economy.invoice(m.data).parts==0)
	check("launch snapshot",m.save_flight({"dock":"","pos":[0,0,-1],"yaw":0,"pitch":0}))

func deliver(m: RefCounted) -> void:
	var p: Vector3=m.PORTS[m.data.destination].point
	check("arrival",m.save_flight({"dock":m.data.destination,"pos":[p.x,p.y,p.z],"yaw":0,"pitch":0}))
	check("station supplies cooling",m.data.voyage.temperature==4 and not m.data.voyage.backup_on)
	check("one click unload and settle",m.act("deliver").ok and m.data.stage=="settled")
	check("no duplicate payment",not m.act("settle").ok)

func _initialize() -> void:
	folder="res://artifacts/coldchain-v7/state-"+str(Time.get_unix_time_from_system()).replace(".","-")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var choices: Array=[]
	for i in 5: choices.append(Cold.choose_plan(i,"none"))
	check("scheduler offers quiet fan and pump",choices.count("none")==3 and choices.count("fan")==1 and choices.count("pump")==1)
	check("no consecutive incident legs",Cold.choose_plan(4,"pump")=="none" and Cold.choose_plan(3,"fan")=="none")
	var m=Mission.new(folder+"/quiet.json")
	prepare(m,"medical","none")
	tick(m,300)
	check("quiet medical trip keeps quality",m.data.voyage.quality==100 and m.data.voyage.temperature==4 and m.data.voyage.event=="none")
	deliver(m)
	check("healthy medical net830",m.data.credits==830 and m.data.receipt.loss==0 and m.data.receipt.parts==0)
	check("new ledger reload",not Mission.new(m.path).read_only and Mission.new(m.path).data.credits==830)
	m=Mission.new(folder+"/fan.json")
	prepare(m,"medical","fan")
	tick(m,13)
	check("no early event",m.data.voyage.event=="none")
	tick(m,2)
	check("fan event is in-flight not preflight",m.data.stage=="rendezvous" and m.data.voyage.event=="fan")
	check("cannot restart undiagnosed fan",not m.act("restart_fan").ok)
	check("diagnosis identifies fan",m.act("diagnose").ok and m.data.voyage.step==1)
	check("fan repair needs no spare",m.act("restart_fan").ok and m.data.voyage.resolved and not m.data.spare_issued)
	tick(m,180)
	check("repaired fan never refires",m.data.voyage.resolved and m.data.voyage.quality==100)
	deliver(m)
	check("fan no parts charge",m.data.credits==830)
	check("next leg remembers actual incident",m.act("next").ok and m.data.voyage.previous_event=="fan" and m.act("accept").ok and m.data.voyage.plan=="none")
	m=Mission.new(folder+"/pump.json")
	prepare(m,"medical","pump")
	tick(m,60)
	check("ignored cooling heats and damages cargo",m.data.voyage.temperature>8 and m.data.voyage.quality<100)
	var quality: float=m.data.voyage.quality
	check("backup available at cargo",m.allowed("backup") and m.act("backup").ok)
	tick(m,30)
	check("backup cools and consumes game time",m.data.voyage.temperature<=6 and m.data.voyage.backup_left==60)
	check("cooling cannot restore quality",m.data.voyage.quality<=quality)
	quality=m.data.voyage.quality
	tick(m,10)
	check("backup stabilizes quality",m.data.voyage.quality==quality)
	check("cannot replace energized pump",not m.act("replace").ok)
	check("pump diagnosis and isolation",m.act("diagnose").ok and m.act("isolate").ok)
	check("missing spare blocks replace",not m.act("replace").ok)
	check("fetch spare during flight",m.act("spare").ok and not m.act("spare").ok)
	check("replace consumes and bills once",m.act("replace").ok and not m.act("replace").ok and m.data.voyage.parts==120 and not m.data.spare)
	check("restore power",m.act("retest").ok and m.data.voyage.resolved and not m.data.voyage.backup_on)
	tick(m,120)
	check("repaired pump stable without free healing",m.data.voyage.quality==quality and m.data.voyage.temperature==4)
	var expected: int=Economy.invoice(m.data).net
	deliver(m)
	check("damage and actual parts included",m.data.receipt.parts==120 and m.data.receipt.loss>0 and m.data.credits==expected)
	check("damaged receipt survives restart",not Mission.new(m.path).read_only and Mission.new(m.path).data.receipt.net==expected)
	var altered: Dictionary=m.data.duplicate(true)
	altered.voyage.quality=100
	check("cannot heal a settled receipt",not m.valid(altered))
	m=Mission.new(folder+"/ignored.json")
	prepare(m,"medical","pump")
	tick(m,600)
	check("quality bounded at zero",m.data.voyage.quality==0)
	deliver(m)
	check("ignored cargo can finish with explicit loss",m.data.receipt.loss==450 and m.data.credits==380 and m.data.receipt.parts==0)
	m=Mission.new(folder+"/empty.json")
	prepare(m,"bulk","pump")
	tick(m,120)
	check("noncold freight has no cooling chores",m.data.voyage.elapsed==0 and m.data.voyage.event=="none" and not m.allowed("backup"))
	deliver(m)
	check("bulk new net1630",m.data.credits==1630)
	# Real previous-version fixtures, copied before any mutation.
	var source:="res://artifacts/economy-v6/packed-trade.json"
	var old:=FileAccess.get_file_as_string(source)
	var migrated_path:=folder+"/migration.json"
	write(migrated_path,old)
	m=Mission.new(migrated_path)
	check("v3 balances and receipt preserved without writing",not m.read_only and m.data.credits==2370 and m.data.voyage.legacy and FileAccess.get_file_as_string(migrated_path)==old)
	check("immutable pre-coldchain backup",m.act("next").ok and not m.data.voyage.legacy and FileAccess.get_file_as_string(migrated_path+".pre-coldchain-v3")==old)
	check("buy refrigerated trading medicine",m.trade(Economy.quote(m.data,"medicine",2,true)).ok)
	prepare(m,"relief","pump")
	tick(m,600)
	check("own medicine affected independently",m.data.voyage.quality==100 and m.data.economy.hold.medicine.quality==0)
	check("persist hot hover even with unchanged coordinates",m.voyage_dirty and m.save_flight(m.data.flight) and not m.voyage_dirty)
	var reload=Mission.new(m.path)
	check("reload does not reroll or recharge or heal",not reload.read_only and reload.data.voyage.event=="pump" and reload.data.economy.hold.medicine.quality==0 and reload.data.voyage.elapsed==m.data.voyage.elapsed)
	deliver(m)
	check("nonmedical contract unaffected by own cargo loss",m.data.receipt.net==1130 and m.data.receipt.loss==0)
	var q:=Economy.quote(m.data,"medicine",1,false)
	check("damaged medicine price and cost loss",q.total==0 and q.profit==-180 and m.trade(q).ok)
	check("fresh purchase blends not resets old quality",m.trade(Economy.quote(m.data,"medicine",1,true)).ok and m.data.economy.hold.medicine.quality==50)
	q=Economy.quote(m.data,"medicine",2,false)
	check("quality-adjusted sale exact and ledger valid",q.total==270 and m.trade(q).ok and not Mission.new(m.path).read_only and m.data.economy.hold.medicine.quality==100)
	var in_flight:=FileAccess.get_file_as_string("res://artifacts/economy-v6/trade-flow-2.json")
	write(folder+"/inflight-v3.json",in_flight)
	m=Mission.new(folder+"/inflight-v3.json")
	var original:=JSON.stringify(m.data)
	tick(m,600)
	check("old underway contract gains no surprise damage",not m.read_only and m.data.voyage.legacy and JSON.stringify(m.data)==original)
	write(folder+"/future.json",JSON.stringify({"version":99}))
	check("future version protected",Mission.new(folder+"/future.json").read_only)
	write(folder+"/results.json",JSON.stringify({"passed":not failed,"checks":checks},"\t"))
	print("COLDCHAIN_STATE_COMPLETE ",not failed," checks=",checks.size()," path=",folder)
	quit(1 if failed else 0)
