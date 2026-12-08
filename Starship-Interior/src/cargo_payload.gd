extends RefCounted
## Fixed S-1 / L-4 cases. All quantities are physically represented, never scaled to fit.
const Standard=preload("res://src/cargo_standard.gd")
static func kind(order: String, slot: int) -> String:
	if slot==3:return "trade"
	if order=="bulk" or (order=="greenhouse" and slot==0):return "equipment"
	return "medical" if order=="medical" else "supplies"

static func spec(kind_name: String, units: int, upper: bool=false) -> Dictionary:
	assert(units>=0 and units<=(4 if upper else 8),"Cargo exceeds physical pallet capacity")
	var contents: Array=Standard.cells(upper)
	for i in units:contents[i]={"kind":kind_name,"role":"contract" if kind_name=="equipment" else "trade"}
	var result:=Standard.profile(contents,upper);result.kind=kind_name
	return result

static func box(root: Node3D, ship: Node3D, at: Vector3, size: Vector3, mat: String) -> MeshInstance3D:
	var m:=MeshInstance3D.new();m.mesh=BoxMesh.new();m.mesh.size=size;m.material_override=ship.materials[mat];m.layers=3;root.add_child(m);m.position=at
	return m

static func populate(root: Node3D, ship: Node3D, p: Dictionary, secured: bool=true) -> void:
	root.set_meta("payload_spec",p.duplicate(true))
	var size: Vector3=p.size
	# Same full-width handling pallet for every load; pockets stay aligned to the rover.
	box(root,ship,Vector3(0,.15,0),Vector3(1.18,.045,1.08),"cabin_edge")
	for z in [-.49,0,.49]:box(root,ship,Vector3(0,.065,z),Vector3(1.16,.13,.10),"cabin_seal")
	for i in int(p.count):
		var package: Dictionary=p.packages[i];var unit: Vector3=package.size;var at: Vector3=package.at
		var mat: String="cabin_ivory" if package.kind=="medical" else ("cabin_slate" if package.kind=="equipment" else "cabin_panel")
		var m: MeshInstance3D=ship.cabin.form(at,[[0,unit.x-.02,unit.z-.02,0,.06],[.025,unit.x,unit.z,0,.06],[unit.y-.025,unit.x,unit.z,0,.06],[unit.y,unit.x-.02,unit.z-.02,0,.06]],mat)
		m.reparent(root,false);m.name="Package%02d"%i;m.set_meta("standard_code",package.code);m.set_meta("units",package.units)
		for y in [.025,unit.y-.025]:box(root,ship,at+Vector3(0,y,0),Vector3(unit.x,.035,unit.z),"cabin_edge")
		for side in [-1,1]:
			box(root,ship,at+Vector3(side*(unit.x*.5+.004),unit.y*.67,0),Vector3(.008,.055,unit.z*.34),"cabin_seal")
			box(root,ship,at+Vector3(side*(unit.x*.5+.009),unit.y*.32,0),Vector3(.009,.08,unit.z*.25),"cabin_accent")
		if secured:
			for z in [-unit.z*.32,unit.z*.32]:
				box(root,ship,at+Vector3(0,unit.y+.008,z),Vector3(unit.x+.022,.012,.035),"cargo_webbing")
				for side in [-1,1]:box(root,ship,at+Vector3(side*(unit.x*.5+.009),unit.y*.5,z),Vector3(.012,unit.y,.035),"cargo_webbing")
	var label:=Label3D.new();label.font=ship.font;label.text=("设备 / " if p.kind=="equipment" else "货物 / ")+str(p.units)+" U"
	label.font_size=20;label.pixel_size=.002;label.position=Vector3(0,size.y+.08,0);label.billboard=BaseMaterial3D.BILLBOARD_ENABLED;label.layers=3;root.add_child(label)
	# The manifest owns ship/in-transit captions; this tag is revealed on receipt only.
	label.visible=false

static func apply(crate: Node3D, ship: Node3D, kind_name: String, units: int, secured: bool) -> void:
	apply_profile(crate,ship,spec(kind_name,units,crate.get_meta("upper_bay",false)),secured)

static func apply_profile(crate: Node3D, ship: Node3D, p: Dictionary, secured: bool) -> void:
	var key: String=JSON.stringify(p)+str(secured)
	if crate.get_meta("payload_key","")==key:return
	crate.set_meta("payload_key",key)
	if not crate.has_node("LegacyCargo"):
		var old:=Node3D.new();old.name="LegacyCargo";crate.add_child(old)
		for child in crate.get_children():
			if child!=old:child.reparent(old,false)
		old.visible=false
		for shape in old.find_children("*","CollisionShape3D",true,false):shape.set_meta("retired_cargo",true);shape.disabled=true
	if crate.has_node("Payload"):crate.get_node("Payload").free()
	var payload:=Node3D.new();payload.name="Payload";crate.add_child(payload);payload.scale=Vector3.ONE/.66
	populate(payload,ship,p,secured)
	var body:=StaticBody3D.new();body.collision_layer=17;body.collision_mask=0;payload.add_child(body)
	var shape:=CollisionShape3D.new();shape.shape=BoxShape3D.new();shape.shape.size=Vector3(1.20,p.size.y+.02,1.10);shape.position.y=(p.size.y+.02)*.5;body.add_child(shape)
	shape.disabled=not crate.visible
