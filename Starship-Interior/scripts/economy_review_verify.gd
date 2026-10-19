extends SceneTree
const Mission=preload("res://src/mission.gd")
var checks: Array=[]
var failed:=false

func check(title: String, ok: bool) -> void:
	checks.append({"check":title,"passed":ok});failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func _initialize() -> void:
	var folder:="res://artifacts/gameplay-v24/economy-"+str(Time.get_unix_time_from_system()).replace(".","-")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var m=Mission.new(folder+"/damaged-sale.json")
	check("isolated capital from paid bulk delivery",m.select_order("bulk").ok and m.act("accept").ok and m.act("load").ok and m.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}) and m.act("deliver").ok)
	check("buy medicine at actual station price",m.trade(m.Economy.quote(m.data,"medicine",2,true)).ok and m.data.credits==970)
	var damaged: Dictionary=m.data.duplicate(true);damaged.economy.hold.medicine.quality=50.0
	check("damage fixture persists independently",m.commit(damaged,"Isolated 50 percent cargo fixture").ok)
	var q: Dictionary=m.Economy.quote(m.data,"medicine",1,false)
	check("damaged sale commits correct proceeds and cost basis",q.total==135 and q.cost==330 and q.profit==-195 and m.trade(q).ok)
	m=Mission.new(m.path)
	check("damaged sale reloads with valid ledger",not m.read_only and m.data.credits==1105 and m.data.economy.hold.medicine.units==1 and m.data.economy.hold.medicine.quality==50)
	check("new stock blends rather than heals old cargo",m.trade(m.Economy.quote(m.data,"medicine",1,true)).ok and m.data.economy.hold.medicine.quality==75 and not Mission.new(m.path).read_only)
	var file:=FileAccess.open(folder+"/results.json",FileAccess.WRITE)
	file.store_string(JSON.stringify({"passed":not failed,"checks":checks},"\t"));file.close()
	print("ECONOMY_REVIEW_COMPLETE ",not failed," path=",folder)
	quit(1 if failed else 0)
