extends Node3D
## Fixed receiving hardware; follows real manifests, never owns inventory or transactions.
const Standard=preload("res://src/cargo_standard.gd")
const Economy=preload("res://src/economy.gd")
const Entry=preload("res://src/entry_transition.gd")
var game: Node3D
var ship: Node3D
var fixtures: Array[Dictionary]=[]
var handles: Array[Node3D]=[]
var overview: Label3D
var materials: Dictionary={}

func setup(g: Node3D) -> void:
	game=g;ship=g.ship;name="CargoBerths"
	materials.paint=Entry.coating(ship.materials.cabin_slate,"47575e",.70)
	materials.steel=Entry.coating(ship.materials.service_metal,"818a87",.60)
	materials.steel.set_shader_parameter("metalness",.8)
	materials.rubber=ship.materials.cabin_seal
	materials.mark=Entry.coating(ship.materials.cabin_accent,"b69a65",.86)
	for pair in [["empty","344449"],["filled","97b9ac"],["moving","cf9f5c"]]:
		var m:=StandardMaterial3D.new();m.albedo_color=Color(pair[1]);m.metallic=.15;m.roughness=.75;materials[pair[0]]=m
	for bay in 5:build_bay(bay)
	# Flush paint preserves the existing deck height and the straight crew route.
	for side in [-1,1]:
		piece(self,Vector3(side*.78,.020,4.80),Vector3(.025,.004,4.65),"mark",false,"AisleLine")
	for z in [2.65,6.55]:
		var l:=label(self,"通道留空 / KEEP CLEAR",Vector3(0,.025,z),.0012)
		l.rotation=Vector3(-PI*.5,0,0)
	# The former fourth floor bay is working space, not misleading spare capacity.
	for x in [1.53,2.96]:piece(self,Vector3(x,.233,5.85),Vector3(.025,.006,1.64),"mark",false,"ServiceBoundary")
	for z in [5.04,6.66]:piece(self,Vector3(2.245,.233,z),Vector3(1.43,.006,.025),"mark",false,"ServiceBoundary")
	var clear_label:=label(self,"检修留空",Vector3(2.24,.237,5.85),.002)
	clear_label.rotation=Vector3(-PI*.5,0,0)
	# Readable from the central passage even when every pallet is occupied.
	piece(self,Vector3(2.99,1.70,5.8),Vector3(.045,.52,1.35),"paint",true,"CargoOverview")
	overview=label(self,"",Vector3(2.96,1.70,5.8),.00165);overview.rotation.y=-PI*.5
	overview.set_meta("read_only_instrument","cargo_overview")

func piece(root: Node3D, at: Vector3, size: Vector3, mat: String, solid: bool=true, title: String="Receiver") -> MeshInstance3D:
	var mesh: MeshInstance3D=ship.cabin.slab(at,Vector2(size.x,size.z),size.y,minf(.018,minf(size.x,size.z)*.22),"cabin_edge")
	mesh.reparent(root,true);mesh.name=title;mesh.material_override=materials[mat];mesh.layers=3
	if solid:
		var body:=StaticBody3D.new();body.collision_layer=1;body.collision_mask=0;mesh.add_child(body)
		var shape:=CollisionShape3D.new();shape.shape=BoxShape3D.new();shape.shape.size=size;body.add_child(shape)
	return mesh

func label(root: Node3D, text: String, at: Vector3, px: float) -> Label3D:
	var l: Label3D=ship.sign_text(text,at,24,Color("c9d1c9"),PI);l.reparent(root,true);l.pixel_size=px;l.layers=3
	return l

func build_bay(bay: int) -> void:
	var root:=Node3D.new();root.name="Berth"+str(bay);add_child(root)
	var at: Vector3=ship.cargo_crates[bay].position
	var upper: bool=bay in [2,4];var side: float=signf(at.x)
	var support: float=.011 if upper else .066
	var base: float=-.004-support
	for z in [-.49,0,.49]:
		piece(root,at+Vector3(0,-.004-support*.5,z),Vector3(1.18,support,.10),"steel",true,"SupportBed")
	# Entry remains open along X; lips run outside the standard 1.10m depth envelope.
	for z in [-.60,.60]:
		piece(root,at+Vector3(0,(base+.036)*.5,z),Vector3(1.30,.036-base,.045),"steel",true,"GuideRail")
		piece(root,at+Vector3(0,.038,z),Vector3(1.13,.006,.019),"rubber",false,"WearStrip")
		for x in [-.48,.48]:
			piece(root,at+Vector3(x,(base+.054)*.5,z),Vector3(.14,.054-base,.09),"paint",true,"LatchBody")
			var handle:=Node3D.new();handle.name="CaptiveLatch";root.add_child(handle);handle.position=at+Vector3(x,.063,z)
			var lever:=piece(root,handle.position+Vector3(.037,0,0),Vector3(.10,.018,.035),"mark",false,"LatchLever")
			lever.reparent(handle,true);handle.set_meta("closed",false);handle.set_meta("open_angle",-signf(z)*PI*.5);handles.append(handle)
		piece(root,at+Vector3(-side*.64,.042,z),Vector3(.04,.012,.09),"mark",false,"AlignmentMark")
	piece(root,at+Vector3(side*.65,(base+.028)*.5,0),Vector3(.055,.028-base,.88),"rubber",true,"BackStop")
	var face:=Vector3(at.x,1.68 if upper else at.y+base+.165,at.z-.72)
	piece(root,face,Vector3(1.10,.33,.035),"paint",true,"CapacityPlate")
	var id: String="R-%02d" % (1 if bay==2 else 2) if upper else "P-%02d" % (Standard.FLOOR_BAYS.find(bay)+1)
	var heading: Label3D=label(root,id+(" · 4 小箱" if upper else " · 8 小 / 2 大"),face+Vector3(0,.10,-.020),.00135)
	var empty:=label(root,"空位",face+Vector3(0,.005,-.021),.0013)
	var bars: Array[MeshInstance3D]=[]
	var count: int=Standard.BAY_CAPACITY[bay]
	for i in count:
		bars.append(piece(root,face+Vector3((i-(count-1)*.5)*.105,-.115,-.022),Vector3(.08,.018,.007),"empty",false,"CapacityCell"))
	var cargo_label: Label3D=game.mission_props.cargo_labels[bay]
	cargo_label.position=face+Vector3(0,.005,-.024);cargo_label.rotation=Vector3(0,PI,0)
	cargo_label.billboard=BaseMaterial3D.BILLBOARD_DISABLED;cargo_label.pixel_size=.0011
	fixtures.append({"root":root,"heading":heading,"empty":empty,"bars":bars,"id":id,"face":face,"upper":upper,"at":at})

func sync(d: Dictionary, manifest: Array, moving: int=-1, moving_units: int=0) -> void:
	var level: int=Economy.level(d.economy,"hold")
	for old_label in ship.upgrade_art.rack_labels:old_label.visible=false
	for bay in 5:
		var item: Dictionary=fixtures[bay];var p: Dictionary=manifest[bay]
		var installed: bool=not item.upper or level>=(1 if bay==2 else 2)
		if item.root.visible!=installed:ship.upgrade_art.set_installed(item.root,installed)
		var transferring: bool=moving==bay
		var seated: bool=ship.cargo_crates[bay].visible and int(p.units)>0
		var locked: bool=installed and seated and not transferring and Standard.strapped(p,bool(d.secured))
		for i in 4:handles[bay*4+i].set_meta("closed",locked)
		for i in item.bars.size():item.bars[i].material_override=(materials.moving if transferring and i>=maxi(0,int(p.units)-moving_units) else materials.filled) if i<int(p.units) else materials.empty
		item.empty.visible=not game.mission_props.cargo_labels[bay].visible
		item.empty.text="转运中" if transferring else "空位"
		var l: Label3D=game.mission_props.cargo_labels[bay]
		l.position=item.face+Vector3(0,.005,-.024);l.rotation=Vector3(0,PI,0);l.billboard=BaseMaterial3D.BILLBOARD_DISABLED;l.pixel_size=.0011
		l.text=l.text.substr(l.text.find(" · ")+3) if l.text.contains(" · ") else l.text
	var used:=0
	for bay in 5:
		if ship.cargo_crates[bay].visible:used+=int(manifest[bay].units)
	var contract: int=0 if d.stage in ["available","delivered","settled"] else int(d.loaded)*4
	var reserved: int=maxi(contract,Economy.reserved(d))
	var cap: int=Economy.capacity(d.economy)
	var free: int=maxi(0,cap-Economy.units(d.economy)-reserved)
	overview.text="货位状态 · 只读 / STATUS\n在位  %d / %dU · 可用 %dU\n主货位 3 × 8U · 上层 %d × 4U\n自动固定 · 装卸请用入口终端" % [used,cap,free,level]
	if reserved>contract:overview.text+="\n待装合同 %dU" % (reserved-contract)
	elif is_instance_valid(game.cargo_handling) and game.cargo_handling.active:overview.text+="\n装卸中"
	ship.workbay.capacity_label.text="03 货舱 / CARGO · 直行至维修\n在位 %d / %dU · 可用 %dU" % [used,cap,free]

func _process(delta: float) -> void:
	for handle in handles:
		handle.rotation.y=move_toward(handle.rotation.y,0.0 if handle.get_meta("closed",false) else float(handle.get_meta("open_angle")),delta*5.0)
