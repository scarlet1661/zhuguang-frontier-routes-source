extends RefCounted
## Call from the approved headless smoke harness after new_game(). No standalone entry.
## Text metrics, facing and physics rays only; this does not validate rendered readability.
var t: SceneTree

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
