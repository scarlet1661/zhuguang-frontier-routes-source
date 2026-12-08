extends RefCounted
## Call from the approved headless smoke harness after new_game(). No standalone entry.
## Text metrics, facing and physics rays only; this does not validate rendered readability.
var t: SceneTree

class DisplayMission extends "res://src/mission.gd":
	var write_attempts:=0
	func persist(_next: Dictionary) -> bool:
		write_attempts+=1
		return false

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("art wayfinding / "+title,ok,detail)

func text_width(text: String, font: Font, size: int) -> float:
	var width:=0.0
	for line in text.split("\n"):
		width=maxf(width,font.get_string_size(line,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x)
	return width

func run(harness: SceneTree) -> void:
	t=harness
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args():
		check("requires approved headless logic context",false);return
	var g: Node3D=t.game
	var s: Node3D=g.ship
	var saved: String=FileAccess.get_sha256(g.mission.path)
	var state: String=JSON.stringify(g.mission.data)
	# Coordinates are ship-local. Route plaques stay on fixed pressure-frame surfaces.
	for entry in [
		["RouteFlight",Vector3(0,1.65,-2.8),1.0,.7,"驾驶舱"],
		["RouteCargo",Vector3(0,1.65,.5),1.80,.28,"直行至维修"],
		["RouteService",Vector3(0,1.65,5.8),1.80,.28,"维修区"]
	]:
		var sign: Label3D=s.get_node_or_null(entry[0])
		check(str(entry[0])+" exists",is_instance_valid(sign))
		if not is_instance_valid(sign):continue
		var eye: Vector3=s.to_global(entry[1])
		var facing: float=sign.global_basis.z.normalized().dot((eye-sign.global_position).normalized())
		check(str(entry[0])+" faces the approaching crew",facing>.1 and not sign.double_sided,str(facing))
		var query:=PhysicsRayQueryParameters3D.create(eye,sign.global_position,1)
		query.exclude=[g.player.get_rid()]
		check(str(entry[0])+" is not behind a solid partition",s.get_world_3d().direct_space_state.intersect_ray(query).is_empty())
		var width:=text_width(sign.text,sign.font,sign.font_size)*sign.pixel_size
		var height: float=(sign.font.get_height(sign.font_size)+sign.line_spacing)*sign.text.split("\n").size()*sign.pixel_size
		check(str(entry[0])+" fits the existing panel",width<float(entry[2]) and height<float(entry[3]),str(Vector2(width,height)))
		check(str(entry[0])+" retains Chinese destination",sign.text.contains(entry[4]))
	# All present terminals, including legacy terminals if this harness loads an old voyage.
	for id in g.mission_props.terminal_nodes:
		var terminal: Node3D=g.mission_props.terminal_nodes[id]
		var prompts:=0
		var fits:=true
		for child in terminal.get_children():
			if child is Label3D:
				if child.text.contains("[ E ] 操作 / USE"):prompts+=1
				fits=fits and text_width(child.text,child.font,child.font_size)*child.pixel_size<.46
		check(str(id)+" has one operable prompt within its bezel",terminal.get_meta("operable_terminal",false) and prompts==1 and fits)
	s.cabin.refresh_displays()
	for id in ["helm","cargo","desk"]:
		var display: Dictionary=s.cabin.displays[id]
		var fits:=true
		for line in display.labels:
			fits=fits and text_width(line.text,line.get_theme_font("font"),line.get_theme_font_size("font_size"))<=712
		check(id+" is explicitly read-only",display.labels[0].text.contains("只读") and display.face.get_parent().get_meta("read_only_instrument","")==id)
		check(id+" text fits its viewport",fits)
	var overview: Label3D=g.mission_props.bay_art.overview
	check("cargo status distinguishes readout from loading terminal",overview.text.contains("只读") and overview.text.contains("入口终端") and not overview.text.contains("[E]"))
	check("cargo status fits the existing plate",text_width(overview.text,overview.font,overview.font_size)*overview.pixel_size<1.30 and (overview.font.get_height(overview.font_size)+overview.line_spacing)*overview.text.split("\n").size()*overview.pixel_size<.50)
	check("inspection preserves mission state and save",state==JSON.stringify(g.mission.data) and saved==FileAccess.get_sha256(g.mission.path))
	audit_cold_readout()

func audit_cold_readout() -> void:
	var g: Node3D=t.game
	var original=g.mission
	if not original.path.begins_with("res://artifacts/"):
		check("cold readout requires isolated save",false);return
	var probe_path: String=original.path+".art-display-unused"
	if FileAccess.file_exists(probe_path) or FileAccess.file_exists(probe_path+".bak"):
		check("cold readout requires fresh memory-only probe",false);return
	var saved: String=original.disk_token()
	var original_state: Dictionary=original.data.duplicate(true)
	var original_dock: String=g.flight.dock
	var probe:=DisplayMission.new(probe_path)
	g.mission=probe
	var evidence: Array=[]
	# Presentation fixtures are in-memory snapshots, not fabricated player saves.
	# Only Cold.valid is required here; no trades, contract transitions or persistence occur.
	var cases: Array=[
		{"id":"own_only","own":2,"cq":100.0,"oq":62.0},
		{"id":"contract_only","contract":true,"cq":92.0,"oq":62.0},
		{"id":"mixed","contract":true,"own":2,"cq":92.0,"oq":62.0},
		{"id":"mixed_reversed","contract":true,"own":2,"cq":62.0,"oq":92.0},
		{"id":"mixed_full_quality","contract":true,"own":2,"cq":100.0,"oq":100.0},
		{"id":"own_zero_quality","own":2,"cq":100.0,"oq":0.0},
		{"id":"ordinary","cq":92.0,"oq":62.0},
		{"id":"unloaded_medical","order":"medical","stage":"loading","cq":92.0,"oq":62.0},
		{"id":"delivered_medical","contract":true,"stage":"delivered","cq":92.0,"oq":62.0},
		{"id":"docked","contract":true,"own":2,"dock":"haven","cq":92.0,"oq":62.0},
		{"id":"fan_fault","own":2,"fault":"fan","cq":100.0,"oq":62.0},
		{"id":"pump_fault","contract":true,"own":2,"fault":"pump","cq":92.0,"oq":62.0},
		{"id":"backup","own":2,"fault":"pump","backup":true,"cq":100.0,"oq":62.0},
		{"id":"docked_fault","own":2,"dock":"haven","fault":"pump","cq":100.0,"oq":62.0},
		{"id":"recovered_hot","contract":true,"own":2,"fault":"fan","recovered":true,"cq":92.0,"oq":62.0},
		{"id":"recovered_cooled","contract":true,"own":2,"fault":"fan","recovered":true,"cool_down":true,"cq":92.0,"oq":62.0}
	]
	for sample in cases:
		probe.data=probe.initial()
		var d: Dictionary=probe.data
		d.order_key=sample.get("order","medical" if sample.get("contract",false) else "relief")
		d.stage=sample.get("stage","rendezvous" if sample.get("contract",false) else "available")
		d.loaded=1 if sample.get("contract",false) else 0
		d.economy.hold.medicine={"units":sample.get("own",0),"cost":0,"quality":sample.oq}
		d.economy.hold.food={"units":2,"cost":0}
		d.flight.dock=sample.get("dock","");g.flight.dock=d.flight.dock
		d.voyage.quality=sample.cq;d.voyage.temperature=12.5
		if sample.has("fault"):
			d.voyage.plan=sample.fault;d.voyage.event=sample.fault;d.voyage.elapsed=18.0
			d.voyage.backup_on=sample.get("backup",false)
			if sample.get("recovered",false):
				d.voyage.step=1
				probe.Cold.act(d,"restart_fan")
		if sample.get("cool_down",false):probe.Cold.advance(d,30.0)
		var state: Dictionary=d.duplicate(true)
		g.ship.cabin.refresh_displays()
		var lines: Array=[]
		var fits:=true
		for label in g.ship.cabin.displays.cargo.labels:
			lines.append(label.text)
			fits=fits and not label.text.contains("\n") and text_width(label.text,label.get_theme_font("font"),label.get_theme_font_size("font_size"))<=712
		var title: String="cold readout / "+sample.id
		check(title+" valid cold-chain snapshot",probe.Cold.valid(d))
		check(title+" five lines fit existing viewport",lines.size()==5 and fits)
		var contract: bool=probe.Cold.has_contract(d)
		var own: bool=d.economy.hold.medicine.units>0
		var cold: bool=probe.Cold.has_cargo(d)
		var quality: String=str(lines[3])
		var quality_ok: bool=(quality.contains("委托 %.1f%%" % d.voyage.quality) if contract else not quality.contains("委托")) and (quality.contains("自营药品 %.1f%%" % d.economy.hold.medicine.quality) if own else not quality.contains("自营药品"))
		if cold:quality_ok=quality_ok and quality.contains("品质")
		else:quality_ok=quality_ok and not quality.contains("%")
		check(title+" quality identifies each actual cargo source",quality_ok,quality)
		check(title+" temperature separate from quality",(str(lines[2]).contains("%.1f" % d.voyage.temperature) and str(lines[2]).contains("柜温") and not str(lines[2]).contains("品质")) if cold else not str(lines[2]).contains("°C"),str(lines[2]))
		check(title+" cooling status matches actual dock fault or backup",lines[1]==(probe.Cold.status(d) if cold else "常温货运"),str(lines[1]))
		if cold and probe.Cold.broken(d):check(title+" unresolved device still points to service",str(lines[4]).contains("维修"),str(lines[4]))
		if sample.get("recovered",false):
			check(title+" repair never restores lost quality",d.voyage.quality<=sample.cq and d.economy.hold.medicine.quality<=sample.oq and not str(lines[4]).contains("维修"))
		var actual: int=(int(d.loaded)*4 if contract else 0)+probe.Economy.units(d.economy)
		check(title+" actual cargo total retained",str(lines[4]).contains(str(actual)+" U"),str(lines[4]))
		check(title+" display update does not mutate or persist",d==state and probe.write_attempts==0 and original.disk_token()==saved)
		evidence.append({"case":sample.id,"lines":lines,"contract_quality":d.voyage.quality,"own_quality":d.economy.hold.medicine.quality,"contract_active":contract,"own_units":d.economy.hold.medicine.units,"temperature":d.voyage.temperature})
	# The modern flow removes bridge/observation only, not the living-area terminal.
	var station: Dictionary=g.mission_props.STATIONS.contracts
	var terminal: Node3D=g.mission_props.terminal_nodes.get("contracts")
	check("desk target exists in modern flow",is_instance_valid(terminal) and terminal.is_visible_in_tree() and terminal.get_meta("operable_terminal",false) and g.mission_props.nearby(station.point)=="contracts")
	check("desk target is across the cabin from the desk",terminal.position.x<0 and g.ship.cabin.displays.desk.face.get_parent().position.x>0)
	var unused: bool=not FileAccess.file_exists(probe_path) and not FileAccess.file_exists(probe_path+".bak")
	g.mission=original;g.flight.dock=original_dock;g.ship.cabin.refresh_displays()
	check("cold readout restores campaign and leaves no probe save",original.data==original_state and original.disk_token()==saved and probe.write_attempts==0 and unused)
	var screens: Dictionary={}
	for id in ["cargo","desk"]:
		var display: Dictionary=g.ship.cabin.displays[id]
		var rows: Array=[]
		for label in display.labels:
			rows.append({"position_px":[label.position.x,label.position.y],"font_size":label.get_theme_font_size("font_size"),"font_color":label.get_theme_color("font_color").to_html(),"font_name":label.get_theme_font("font").get_font_name()})
		screens[id]={"viewport_size_px":[display.viewport.size.x,display.viewport.size.y],"panel_size_m":[display.face.mesh.size.x,display.face.mesh.size.y],"background_color":display.viewport.get_child(0).color.to_html(),"rows":rows}
	# Evidence only, beneath the approved harness output directory; never a save fixture.
	FileAccess.open(t.output_dir.path_join("art-cold-readout.json"),FileAccess.WRITE).store_string(JSON.stringify({"cases":evidence,"screens":screens,"gpu_validation":false,"probe_write_attempts":probe.write_attempts},"\t"))
