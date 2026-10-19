extends SceneTree
const Mission=preload("res://src/mission.gd")
var checks: Array=[]
var failed:=false
var output: String

func check(title: String, ok: bool) -> void:
	checks.append({"check":title,"passed":ok})
	failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func frames(count: int=12) -> void:
	for i in count: await physics_frame

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output=ProjectSettings.globalize_path(arg.trim_prefix("--capture-output="))
	if path.is_empty() or output.is_empty(): quit(2); return
	var expected: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(output+"/expected.json"))
	var before:=FileAccess.get_sha256(path)
	var m=Mission.new(path)
	check("new process reads final wallet and damaged receipt",not m.read_only and m.data.credits==expected.credits and m.data.receipt.loss==expected.loss and m.data.receipt.quality==expected.quality and m.data.receipt.parts==120)
	check("delivered goods and incident remain resolved",m.data.flight.dock==expected.dock and m.data.economy.hold.medicine.units==0 and m.data.voyage.resolved and not m.allowed("settle"))
	var game=load("res://src/main.tscn").instantiate()
	game.auto_mode=true
	root.add_child(game)
	await frames()
	check("loaded client displays correct receipt state",game.mission.data.credits==expected.credits and not game.ship.cargo_crates[0].visible and not game.ship.cargo_crates[3].visible)
	# Runtime safety uses another path, never rewrites the completed playthrough.
	m=game.mission
	m.path=path+".runtime-fixture"
	m.source_token=m.disk_token()
	m.data=m.initial()
	var d: Dictionary=m.data
	d.order_key="medical"
	d.stage="rendezvous"
	d.loaded=1
	d.secured=true
	d.life=true
	d.power=true
	d.voyage.prepared=true
	d.voyage.plan="pump"
	d.voyage.event="pump"
	d.voyage.elapsed=40.0
	d.voyage.temperature=12.0
	d.voyage.quality=97.0
	game.flight.dock=""
	game.flight.space_position=Vector3(0,0,-3000)
	d.flight=game.flight.snapshot()
	check("runtime fixture persists",m.persist(d))
	game.flight.update_world()
	game.hud.menu.hide()
	game.player.active=true
	await frames(35)
	check("hover still updates thermal simulation",game.flight.speed==0 and m.voyage_dirty and m.data.voyage.quality<97)
	check("unchanged flight snapshot still saves cargo",game.flight.checkpoint() and not m.voyage_dirty and Mission.new(m.path).data.voyage.quality==m.data.voyage.quality)
	game.hud.menu.show()
	var frozen:=JSON.stringify(m.data.voyage)
	await frames()
	check("pause blocks thermal clock",JSON.stringify(m.data.voyage)==frozen)
	game.hud.menu.hide()
	game.hud.map_open=true
	await frames()
	check("map blocks thermal clock",JSON.stringify(m.data.voyage)==frozen)
	game.hud.map_open=false
	game.mission_ui.open("engineering")
	frozen=JSON.stringify(m.data.voyage)
	await frames()
	check("terminal blocks thermal clock",JSON.stringify(m.data.voyage)==frozen)
	game.mission_ui.close()
	var token: String=m.source_token
	m.source_token="deliberate-stale-test-token"
	m.voyage_dirty=true
	check("failed thermal save stops simulation safely",not game.flight.checkpoint() and game.flight.faulted_save and game.flight.blocked())
	frozen=JSON.stringify(m.data.voyage)
	await frames()
	check("save failure causes no further cargo loss",JSON.stringify(m.data.voyage)==frozen)
	m.source_token=token
	check("successful retry clears save stop",game.flight.checkpoint() and not game.flight.faulted_save)
	check("finished transport file never rewritten by runtime tests",FileAccess.get_sha256(path)==before)
	var f:=FileAccess.open(output+"/reload-safety.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"passed":not failed,"checks":checks},"\t"))
	f.close()
	print("COLDCHAIN_RELOAD_SAFETY ",not failed," checks=",checks.size())
	quit(1 if failed else 0)
