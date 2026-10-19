extends SceneTree
const Mission=preload("res://src/mission.gd")
const Economy=preload("res://src/economy.gd")
var checks: Array=[]
var failed:=false
var folder:="res://artifacts/delivery-state-"+str(Time.get_unix_time_from_system()).replace(".","-")

func check(title: String, ok: bool) -> void:
	checks.append({"check":title,"passed":ok})
	failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func arrived_fixture(name: String, kind: String="medical") -> RefCounted:
	var m=Mission.new(folder+"/"+name+".json")
	check(name+" accepts and loads",m.select_order(kind).ok and m.act("accept").ok and m.act("load").ok)
	check(name+" arrives",m.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}))
	return m

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var m=Mission.new(folder+"/guards.json")
	check("empty contract cannot deliver",not m.act("deliver").ok)
	check("accept and load for guard tests",m.act("accept").ok and not m.act("deliver").ok and m.act("load").ok)
	check("origin station cannot deliver",not m.act("deliver").ok)
	check("near destination flight snapshot",m.save_flight({"dock":"","pos":[0,0,-5999],"yaw":0,"pitch":0}))
	check("proximity without docking cannot deliver",not m.act("deliver").ok)
	for stage in ["rendezvous","handover","delivered"]:
		m=arrived_fixture(stage)
		m.data.stage=stage
		check(stage+" legacy progress fixture saved",m.persist(m.data))
		var hash_before:=FileAccess.get_sha256(m.path)
		m=Mission.new(m.path)
		check(stage+" reload never pays automatically",m.data.stage==stage and m.data.credits==0 and FileAccess.get_sha256(m.path)==hash_before)
		for terminal in ["contracts","cargo","bridge","observation"]:
			var actions: Array=m.panel(terminal).actions
			check(stage+" single action at "+terminal,actions.size()==1 and actions[0].id=="deliver" and actions[0].enabled)
		check(stage+" atomic delivery",m.act("deliver").ok and m.data.stage=="settled" and m.data.credits==830 and Economy.reserved(m.data)==0)
		check(stage+" saves original backup",FileAccess.get_sha256(m.path+".bak")==hash_before)
		var paid_hash:=FileAccess.get_sha256(m.path)
		check(stage+" cannot repeat old or new payout",not m.act("deliver").ok and not m.act("settle").ok and not m.act("handover").ok and FileAccess.get_sha256(m.path)==paid_hash)
		m=Mission.new(m.path)
		check(stage+" payment persists once",not m.read_only and m.data.credits==830 and m.data.paid.size()==1 and m.data.economy.ledger.size()==1)
		check(stage+" next contract keeps earnings",m.act("next").ok and m.data.destination=="haven" and m.data.credits==830)
	# Actual repair charge and loss use the existing invoice, without free healing.
	m=arrived_fixture("damaged")
	m.data.voyage.plan="pump"; m.data.voyage.event="pump"; m.data.voyage.elapsed=40.0
	m.data.voyage.trigger_at=14.0; m.data.voyage.quality=54.9
	m.data.voyage.step=3; m.data.voyage.parts=120; m.data.voyage.resolved=true
	m.data.spare_issued=true; m.data.spare=false
	check("damaged fixture valid",m.persist(m.data))
	var bill:=Economy.invoice(m.data)
	check("damaged medical pays exact net503",m.act("deliver").ok and m.data.credits==503 and m.data.receipt.parts==120 and m.data.receipt.loss==207 and m.data.receipt.net==bill.net)
	check("receipt survives reload without healing",Mission.new(m.path).data.voyage.quality==54.9 and Mission.new(m.path).data.receipt.quality==54)
	m=arrived_fixture("unrepaired")
	m.data.voyage.plan="fan"; m.data.voyage.event="fan"; m.data.voyage.elapsed=40.0; m.data.voyage.trigger_at=14.0
	m.data.voyage.quality=70.0
	check("station can accept damaged freight without mandatory repair",m.act("deliver").ok and m.data.credits==695 and not m.data.voyage.resolved and m.data.receipt.parts==0)
	# Full mixed hold from an existing earned-money fixture, including own drugs.
	var source:="res://artifacts/starter-v8/packed-full.json"
	var source_hash:=FileAccess.get_sha256(source)
	m=Mission.new(folder+"/mixed.json")
	m.data=Mission.new(source).data.duplicate(true)
	m.data.order_key="medical"; m.data.loaded=1
	m.data.voyage.prepared=true
	check("mixed fixture arrives",m.save_flight({"dock":"haven","pos":[0,0,0],"yaw":0,"pitch":0}))
	check("purchase own medical freight",m.trade(Economy.quote(m.data,"medicine",1,true)).ok)
	m.data.economy.hold.medicine.quality=71.0
	check("own cargo condition saved",m.persist(m.data))
	var hold: Dictionary=m.data.economy.hold.duplicate(true)
	var balance: int=m.data.credits
	check("delivery pays only contract",m.act("deliver").ok and m.data.credits==balance+830)
	check("own goods cost and quality remain",m.data.economy.hold==hold and Economy.units(m.data.economy)==5 and m.data.economy.hold.medicine.quality==71)
	check("source fixture untouched",FileAccess.get_sha256(source)==source_hash)
	# Concurrent writes cannot cause unload without payment, or overwrite money.
	m=arrived_fixture("conflict")
	var other=Mission.new(m.path)
	check("another instance saves a newer revision",other.act("spare").ok)
	check("failed delivery leaves cargo and wallet together",not m.act("deliver").ok and m.data.stage=="rendezvous" and m.data.loaded==1 and m.data.credits==0 and m.data.paid.is_empty())
	check("newer save remains intact",Mission.new(m.path).data.spare and Mission.new(m.path).data.stage=="rendezvous")
	m=Mission.new(m.path)
	check("fresh instance can complete once",m.act("deliver").ok and m.data.credits==830 and not other.act("deliver").ok)
	m.read_only=true
	check("protected save cannot pay",not m.act("deliver").ok)
	# Original station-only contracts retain their promised historical invoice.
	m=Mission.new(folder+"/legacy.json")
	m.data.transport=false; m.data.voyage.legacy=true; m.data.stage="rendezvous"
	m.data.loaded=3; m.data.secured=true; m.data.life=true; m.data.power=true
	m.data.fault_step=3; m.data.spare_issued=true
	check("legacy station contract valid",m.persist(m.data))
	check("legacy single delivery preserves original net1010",m.act("deliver").ok and m.data.credits==1010 and not Mission.new(m.path).read_only)
	var f:=FileAccess.open(folder+"/results.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"passed":not failed,"checks":checks},"\t")); f.close()
	print("DELIVERY_STATE_COMPLETE ",not failed," path=",folder)
	quit(1 if failed else 0)
