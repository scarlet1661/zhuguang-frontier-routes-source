extends SceneTree
const Mission=preload("res://src/mission.gd")
var checks: Array=[]

func check(title: String,ok: bool) -> void:
	checks.append({"check":title,"passed":ok})
	print(("PASS " if ok else "FAIL ")+title)

func write(path: String,value: String) -> void:
	var f:=FileAccess.open(path,FileAccess.WRITE)
	f.store_string(value)
	f.close()

func _initialize() -> void:
	var folder:="res://artifacts/flight-v5/migration-"+str(Time.get_unix_time_from_system()).replace(".","-")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var sample=Mission.new(folder+"/unused.json")
	var d: Dictionary=sample.initial()
	d.stage="fault"
	d.loaded=3
	d.secured=true
	d.life=true
	d.power=true
	d.fault_step=2
	d.journal=["旧版任务：已装齐物资、完成检查、隔离回路。"]
	for k in ["flight","destination","transport","order_key","economy"]: d.erase(k)
	var payload:=JSON.stringify(d)
	var original:=JSON.stringify({"version":1,"payload":payload,"sha256":payload.sha256_text()})
	var path:=folder+"/fault.json"
	write(path,original)
	var m=Mission.new(path)
	check("ongoing v1 cargo inspections repair and journal preserved",m.data.loaded==3 and m.data.life and m.data.power and m.data.secured and m.data.fault_step==2 and m.data.journal==d.journal and not m.data.transport)
	check("v1 load is read-only until action",FileAccess.get_file_as_string(path)==original)
	check("legacy pending repair continues",m.act("spare").ok and m.act("replace").ok and m.act("retest").ok)
	check("immutable backup survives repeated saves",FileAccess.get_file_as_string(path+".pre-flight-v1")==original)
	for action in ["release","dispatch","handover","settle"]: check("legacy current contract "+action,m.act(action).ok)
	check("legacy payout preserved and next contract upgrades",m.data.credits==1010 and m.act("next").ok and m.data.credits==1010 and m.data.transport and m.data.destination=="relay")
	var recovered_path:=folder+"/recovered.json"
	write(recovered_path,"broken-old-primary")
	write(recovered_path+".bak",original)
	var recovered=Mission.new(recovered_path)
	check("v1 backup recovers original progress",not recovered.read_only and recovered.data.fault_step==2)
	check("backup-based migration keeps permanent v1 copy",recovered.act("spare").ok and recovered.act("replace").ok and FileAccess.get_file_as_string(recovered_path+".pre-flight-v1")==original)
	var kept:=false
	for file in DirAccess.get_files_at(ProjectSettings.globalize_path(folder)):
		if file.contains(".corrupt-"): kept=true
	check("damaged original also preserved",kept)
	var report:=FileAccess.open("res://artifacts/flight-v5/migration-results.json",FileAccess.WRITE)
	report.store_string(JSON.stringify(checks,"\t"))
	report.close()
	var ok:=true
	for c in checks: ok=ok and c.passed
	quit(0 if ok else 1)
