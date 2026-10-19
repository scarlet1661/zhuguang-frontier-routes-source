extends SceneTree
const Mission=preload("res://src/mission.gd")
const Economy=preload("res://src/economy.gd")
var results: Array=[]
var failed:=false
var folder:="res://artifacts/departure-state-"+str(Time.get_unix_time_from_system()).replace(".","-")

func check(title: String, ok: bool) -> void:
	results.append({"check":title,"passed":ok})
	failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	for kind in Economy.ORDERS:
		var m=Mission.new(folder+"/"+kind+".json")
		check(kind+" select and accept",m.select_order(kind).ok and m.act("accept").ok)
		check(kind+" load once prepares whole order",m.act("load").ok and m.data.loaded==m.batch_count() and m.data.stage=="rendezvous" and m.checks_complete())
		check(kind+" no free parts or forced incident",not m.data.spare_issued and m.data.voyage.parts==0 and m.data.voyage.event=="none")
		check(kind+" repeat loading has no effect",not m.act("load").ok)
		check(kind+" departure state survives reload",Mission.new(m.path).data.stage=="rendezvous" and not Mission.new(m.path).read_only)
		check(kind+" no arrival or payout before travel",not m.act("dispatch").ok and not m.act("settle").ok)
	# Previous routine-check saves resume without modifying their source file.
	for stage in ["loading","checks","ready"]:
		var m=Mission.new(folder+"/old-"+stage+".json")
		m.data.order_key="bulk"
		m.data.stage=stage
		m.data.loaded=2 if stage=="loading" else 5
		if stage=="ready":
			m.data.secured=true; m.data.life=true; m.data.power=true
		check("old "+stage+" fixture valid",m.persist(m.data))
		var hash_before:=FileAccess.get_sha256(m.path)
		var resumed=Mission.new(m.path)
		check("old "+stage+" read leaves disk unchanged",not resumed.read_only and FileAccess.get_sha256(m.path)==hash_before)
		if stage=="loading": check("partial bulk loads only remaining manifest",resumed.act("load").ok and resumed.data.loaded==5)
		check("old "+stage+" can depart",resumed.data.stage=="rendezvous" and resumed.checks_complete())
		check("old "+stage+" account unchanged",resumed.data.credits==0 and resumed.data.economy==JSON.parse_string(JSON.stringify(m.data.economy)))
		if stage!="loading": check("old "+stage+" persists",resumed.save_flight(resumed.data.flight))
		check("old "+stage+" first write retains original backup",FileAccess.get_sha256(resumed.path+".bak")==hash_before)
	# Existing earned funds, cargo and prices; purchasing after auto securing.
	var m=Mission.new(folder+"/trade.json")
	var fixture:=Mission.new("res://artifacts/starter-v8/packed-full.json")
	m.data=fixture.data.duplicate(true)
	check("loaded trade fixture",m.persist(m.data))
	check("full hold still rejects purchases",not Economy.quote(m.data,"water",1,true).ok)
	check("sell cargo while docked",m.trade(Economy.quote(m.data,"ore",2,false)).ok)
	check("buy medicine after loading auto enables cooling",m.trade(Economy.quote(m.data,"medicine",1,true)).ok and m.data.voyage.prepared and m.data.secured)
	check("trade survives reload without extra checklist",not Mission.new(m.path).read_only and Mission.new(m.path).data.economy.hold.medicine.units==1)
	var q:=Economy.quote(m.data,"water",1,true)
	check("launch checkpoint",m.save_flight({"dock":"","pos":[0,0,-5999],"yaw":0,"pitch":0}))
	check("docked quote cannot trade after departure",not m.trade(q).ok)
	check("underway markets remain read only",not Economy.quote(m.data,"medicine",1,false).ok)
	m.data.voyage.plan="pump"; m.data.voyage.event="pump"; m.data.voyage.elapsed=30.0
	m.data.voyage.trigger_at=14.0; m.data.voyage.temperature=15.0; m.data.economy.hold.medicine.quality=77.0
	check("underway fault saved",m.save_flight(m.data.flight))
	var resumed=Mission.new(m.path)
	check("resume never repairs real fault or heals goods",resumed.data.voyage.event=="pump" and not resumed.data.voyage.resolved and resumed.data.economy.hold.medicine.quality==77)
	# Failed disk commit must not visually load or enable launch in memory.
	m=Mission.new(folder+"/conflict.json")
	check("conflict setup",m.act("accept").ok)
	var other=Mission.new(m.path)
	check("other instance creates newer save",other.act("spare").ok)
	check("loading conflict preserves old state",not m.act("load").ok and m.data.loaded==0 and m.data.stage=="loading" and not m.data.secured)
	var f:=FileAccess.open(folder+"/results.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"passed":not failed,"checks":results},"\t")); f.close()
	print("DEPARTURE_STATE_COMPLETE ",not failed," path=",folder)
	quit(1 if failed else 0)
