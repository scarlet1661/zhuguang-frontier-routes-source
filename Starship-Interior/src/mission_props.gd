extends Node3D
const Standard=preload("res://src/cargo_standard.gd")
const Payload=preload("res://src/cargo_payload.gd")

var game: Node3D
var markers: Dictionary = {}
var terminal_nodes: Dictionary = {}
var pump_indicator: MeshInstance3D
var spare_prop: MeshInstance3D
var cargo_labels: Array[Label3D] = []
var pump_status: Label3D
var trade_label: Label3D
var cold_label: Label3D
var cold_indicator: MeshInstance3D
var bay_art: Node3D

const STATIONS := {
	"contracts":{"name":"生活区 · 委托终端","point":Vector3(-1.15,0,.65),"marker":Vector3(-1.92,1.85,.65)},
	"cargo":{"name":"货舱 · 装卸与冷藏","point":Vector3(0,0,3.1),"marker":Vector3(-.85,2.2,3.1)},
	"life":{"name":"生活区 · 生命保障","point":Vector3(1.5,0,-3),"marker":Vector3(2.85,2.1,-3.2)},
	"equipment":{"name":"气闸 · 备件柜","point":Vector3(1.6,0,1),"marker":Vector3(2.45,1.9,1.4)},
	"engineering":{"name":"维修区 · 系统诊断","point":Vector3(1.05,0,8.35),"marker":Vector3(1.85,2.1,8.35)},
	"pump":{"name":"维修区 · C-02 泵组","point":Vector3(-1.05,0,8.35),"marker":Vector3(-1.85,2.1,8.35)},
	"bridge":{"name":"驾驶舱 · 航线信息","point":Vector3(1.4,0,-6.2),"marker":Vector3(1.98,1.85,-6.2)},
	"observation":{"name":"货舱后部 · 接驳通信","point":Vector3(0,0,6.65),"marker":Vector3(.82,2.1,6.65)},
	"crew":{"name":"床铺 · 值班日志","point":Vector3(-1.3,0,-2.3),"marker":Vector3(-1.85,2,-2.3)}
}

func _ready() -> void:
	var s: Node3D=game.ship
	# Three eight-cell floor pallets; upgrades install two four-cell upper trays.
	s.cargo_crates[2].position=Vector3(-2.16,1.90,3.8)
	s.cargo_crates[2].set_meta("upper_bay",true)
	var extra:=Node3D.new();extra.name="UpperCargoRight";s.add_child(extra)
	extra.position=Vector3(2.16,1.90,3.8);extra.scale=Vector3.ONE*.66;extra.set_meta("upper_bay",true)
	s.cargo_crates.append(extra)
	for id in STATIONS:
		var p: Vector3=STATIONS[id].marker
		# Current voyages use the helm for departure and settlement. Keep the
		# historical station identifiers for old-save recovery, not duplicate terminals.
		if id in ["bridge","observation"] and not game.mission.data.voyage.legacy:continue
		var terminal:=Node3D.new()
		terminal_nodes[id]=terminal
		s.add_child(terminal)
		terminal.position=p-Vector3(0,.25,0)
		var direction: Vector3=STATIONS[id].point-p
		terminal.rotation.y=atan2(direction.x,direction.z)
		terminal.scale=Vector3.ONE*.85
		if id=="contracts":
			# Mount flush to the upper galley cabinet, leaving the basin and worktop clear.
			terminal.position=Vector3(-2.10,1.85,.24)
			terminal.rotation.y=PI*.5
			terminal.scale=Vector3.ONE*.8
		var titles: Dictionary={"contracts":["委托 / 市场","TRADE & CONTRACTS"],"cargo":["装卸 / 冷藏","CARGO CONTROL"],"life":["生命保障","AIR & WATER"],"equipment":["备件清单","SPARES INVENTORY"],"engineering":["系统诊断","ENGINEERING"],"pump":["冷却泵组","C-02 SERVICE"],"bridge":["航行调度","FLIGHT DISPATCH"],"observation":["接驳通信","DOCKING COMMS"],"crew":["值班日志","CREW JOURNAL"]}
		s.cabin.task_terminal(terminal,titles[id][0],titles[id][1])
		var l: Label3D=s.sign_text(STATIONS[id].name,p+Vector3(0,.15,0),22,Color("94b5bc"))
		l.billboard=BaseMaterial3D.BILLBOARD_ENABLED
		l.double_sided=true
		l.pixel_size=.003
		markers[id]=l
		if id=="observation":
			var support: MeshInstance3D=s.beam(Vector3(.82,.2,6.65),Vector3(.82,1.85,6.65),.07,"service_metal")
			support.reparent(terminal,true)
	spare_prop=s.cylinder(Vector3(2.55,1.2,1.45),.12,.38,"amber")
	s.box(Vector3(2.55,.9,1.45),Vector3(.65,.12,.45),"dark",false)
	pump_indicator=s.cabin.slab(Vector3(-1.608,1.37,8.6),Vector2(.04,.17),.018,.014,"cyan",Vector3(0,0,-PI*.5))
	s.cabin.slab(Vector3(-1.62,1.24,8.6),Vector2(.13,.36),.025,.025,"cabin_seal",Vector3(0,0,-PI*.5))
	pump_status=s.sign_text("C-02 / ONLINE",Vector3(-1.599,1.24,8.6),18,Color("96d4da"),PI/2)
	pump_status.pixel_size=.0011
	for i in 3:
		var p: Vector3=[Vector3(-2.22,1.95,3.8),Vector3(2.22,1.95,3.8),Vector3(2.22,1.95,5.8)][i]
		var l: Label3D=s.sign_text("",p,21,Color("c9d7d7"))
		l.billboard=BaseMaterial3D.BILLBOARD_ENABLED
		l.double_sided=true
		l.pixel_size=.003
		cargo_labels.append(l)
	trade_label=s.sign_text("",Vector3(-2.22,1.95,5.8),21,Color("a5ddd0"))
	trade_label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
	trade_label.double_sided=true
	trade_label.pixel_size=.003
	cargo_labels.append(trade_label)
	var upper_label: Label3D=s.sign_text("",Vector3(1.412,1.78,3.8),18,Color("c9d7d7"),-PI*.5)
	upper_label.pixel_size=.00135;cargo_labels.append(upper_label)
	cold_indicator=s.box(Vector3(-2.9,2.32,4.8),Vector3(.1,.08,.8),"cyan",false)
	cold_label=s.sign_text("",Vector3(-2.74,2.1,4.8),19,Color("a5ddd0"),PI/2)
	cold_label.pixel_size=.003
	bay_art=preload("res://src/cargo_bay_art.gd").new();s.add_child(bay_art);bay_art.setup(game)
	game.mission.changed.connect(sync)
	sync()

func _process(_delta: float) -> void:
	for id in markers:
		markers[id].visible=not game.player.external_view and game.player.position.distance_to(STATIONS[id].point)<4.0

func collision_visibility(node: Node, shown: bool) -> void:
	if node is CollisionShape3D: node.set_deferred("disabled",not shown or node.get_meta("retired_cargo",false))
	for child in node.get_children(): collision_visibility(child,shown)

func sync() -> void:
	var d: Dictionary = game.mission.data
	# An old contract can finish without reloading the scene. Remove its redundant
	# physical terminals when the next contract enters the modern one-click flow.
	if not d.voyage.legacy:
		for id in ["bridge","observation"]:
			if terminal_nodes.has(id):terminal_nodes[id].queue_free();terminal_nodes.erase(id)
			if markers.has(id):markers[id].queue_free();markers.erase(id)
	game.ship.workbay.sync(d)
	game.ship.upgrade_art.sync(d)
	var active: String = game.mission.objective().station
	for id in markers:
		markers[id].modulate = Color("ffd391") if id==active else Color("71949f")
		markers[id].text = ("◆ " if id==active else "")+STATIONS[id].name
	var manifest: Array=Standard.plan(d)
	for i in 5:
		var crate: Node3D=game.ship.cargo_crates[i]
		var p: Dictionary=manifest[i];var shown: bool=p.units>0
		crate.visible=shown;collision_visibility(crate,shown)
		Payload.apply_profile(crate,game.ship,p,Standard.strapped(p,bool(d.secured)))
		var label: Label3D=cargo_labels[i];label.visible=shown
		label.text=Standard.label_text(p,i,d)
	spare_prop.visible = not d.spare_issued
	var broken: bool = d.stage=="fault" or game.mission.Cold.broken(d)
	var isolated: bool=int(d.fault_step)>=2 if d.voyage.legacy else (d.voyage.event=="pump" and int(d.voyage.step)>=2)
	pump_indicator.material_override = game.ship.materials["amber" if broken and isolated else ("red" if broken else "cyan")]
	pump_status.text = "C-02 / "+(["FAULT","FAULT","ISOLATED","REPLACED"][int(d.fault_step)] if broken else "ONLINE")
	if not d.voyage.legacy:
		pump_status.text="C-02 / "+("ISOLATED" if d.voyage.step==2 else ("FAULT" if broken else "ONLINE"))
	cold_label.text=game.mission.Cold.status(d)+"\n%.1f°C · 应急电池 %d秒" % [float(d.voyage.temperature),int(ceil(d.voyage.backup_left))]
	cold_indicator.material_override=game.ship.materials["red" if d.voyage.temperature>8 else ("amber" if broken else "cyan")]
	var emergency: bool=broken and (d.voyage.legacy or d.flight.dock.is_empty())
	if game.ship.emergency!=emergency: game.ship.set_emergency(emergency)
	# A signal may refresh labels during handling; pending cases must not pop in.
	if is_instance_valid(game.cargo_handling) and game.cargo_handling.active:game.cargo_handling.sync_visibility()
	else:bay_art.sync(d,manifest)

func nearby(pos: Vector3) -> String:
	var result := ""
	var nearest := 1.25
	for id in STATIONS:
		if id in ["bridge","observation"] and not game.mission.data.voyage.legacy:continue
		var p: Vector3 = STATIONS[id].point
		if absf(pos.y-p.y)>0.7: continue
		var distance := Vector2(pos.x-p.x,pos.z-p.z).length()
		if distance<nearest:
			nearest=distance
			result=id
	return result
