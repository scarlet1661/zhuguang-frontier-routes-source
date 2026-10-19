extends Node3D
## Original compact side-loader: powered wheel pods, lift guides and nested forks.
const HALF:=Vector2(.75,.69)
var ship: Node3D
var chassis: Node3D
var tool: Node3D
var wheels: Array[Node3D]=[]
var guides: Array[MeshInstance3D]=[]
var reaches: Array[MeshInstance3D]=[]
var bodies: Array[StaticBody3D]=[]
var lamps: Array[MeshInstance3D]=[]
var tines: Array[MeshInstance3D]=[]
var travel:=0.0
var last_position:=Vector3.ZERO
var posed:=false

func box(root: Node3D, at: Vector3, size: Vector3, material: String, solid: bool=false) -> MeshInstance3D:
	var mesh:=MeshInstance3D.new();mesh.mesh=BoxMesh.new();mesh.mesh.size=size
	mesh.material_override=ship.materials[material];mesh.layers=3;root.add_child(mesh);mesh.position=at
	if solid:
		var body:=StaticBody3D.new();body.collision_layer=0;body.collision_mask=0;mesh.add_child(body);bodies.append(body)
		var shape:=CollisionShape3D.new();shape.shape=BoxShape3D.new();shape.shape.size=size;body.add_child(shape)
	return mesh

func setup(s: Node3D) -> void:
	ship=s;name="CargoRover"
	chassis=Node3D.new();chassis.name="PoweredChassis";add_child(chassis)
	# Open centre straddles the container; visible wheels stay outside its shell.
	for side in [-1,1]:
		box(chassis,Vector3(side*.675,.16,0),Vector3(.13,.19,1.18),"cabin_slate",true)
		box(chassis,Vector3(side*.665,.263,0),Vector3(.14,.025,.94),"cabin_accent")
		box(chassis,Vector3(side*.665,.10,0),Vector3(.15,.05,1.24),"cabin_seal")
		for z in [-.45,.45]:
			var steer:=Node3D.new();chassis.add_child(steer);steer.position=Vector3(side*.66,.085,z)
			var wheel:=Node3D.new();steer.add_child(wheel);wheels.append(wheel)
			var tire:=MeshInstance3D.new();var cylinder:=CylinderMesh.new();cylinder.top_radius=.085;cylinder.bottom_radius=.085;cylinder.height=.10;cylinder.radial_segments=16
			tire.mesh=cylinder;tire.material_override=ship.materials.cabin_seal;tire.layers=3;wheel.add_child(tire);tire.rotation.z=PI*.5
			for angle in [0,PI*.5,PI,PI*1.5]:
				var spoke:=box(wheel,Vector3(side*.052,sin(angle)*.042,cos(angle)*.042),Vector3(.012,.025,.065),"service_metal")
				spoke.rotation.x=-angle
			lamps.append(box(chassis,Vector3(side*.665,.20,z+signf(z)*.16),Vector3(.085,.05,.025),"amber"))
	# Two side-mounted guides raise the load to rack height; the wheelbase stays
	# on the aisle floor. The telescopic bridge is supported by the receiving rack.
	for side in [-1,1]:
		for z in [-.28,.28]:
			var guide:=box(self,Vector3.ZERO,Vector3(.08,.1,.08),"service_metal",true)
			guide.set_meta("side",side);guide.set_meta("z",z);guides.append(guide)
			for stage in 3:
				var rail:=box(self,Vector3.ZERO,Vector3(.12,.055-stage*.009,.095-stage*.012),"cabin_edge" if stage==0 else "service_metal",true)
				rail.set_meta("stage",stage);rail.set_meta("z",z);rail.set_meta("side",side);reaches.append(rail)
	tool=Node3D.new();tool.name="ForkCarriage";add_child(tool)
	for side in [-1,1]:
		for z in [-.28,.28]:
			for stage in 5:
				var tine:=box(tool,Vector3.ZERO,Vector3(.12,.045-stage*.004,.085-stage*.006),"service_metal",true)
				tine.set_meta("stage",stage);tine.set_meta("side",side);tine.set_meta("z",z);tines.append(tine)
	set_enabled(false)

func pose(base: Vector3, case_at: Vector3, loaded: bool, retract: float=1.0) -> void:
	position=base
	var offset:=case_at-base
	# Retract horizontally above the rack lip, then lower over the clear aisle.
	# Lowering and retracting together would sweep the forks through the rack deck.
	var reach: float=clampf((retract-.25)/.75,0,1)
	offset.x*=reach
	offset.y=lerpf(.02,offset.y,clampf(retract/.25,0,1))
	tool.position=offset
	for guide in guides:
		var height: float=maxf(.06,offset.y+.095-.04)
		guide.position=Vector3(float(guide.get_meta("side"))*.665,.04+height*.5,float(guide.get_meta("z")));guide.scale.y=height/.1
	for rail in reaches:
		var stage: int=rail.get_meta("stage")
		var length: float=.12+absf(offset.x)/3
		rail.scale.x=length/.12
		rail.position=Vector3(float(rail.get_meta("side"))*.665+offset.x*(stage+.5)/3,offset.y+.095,float(rail.get_meta("z")))
	for tine in tines:
		var amount: float=reach if loaded else retract
		tine.position=Vector3(float(tine.get_meta("side"))*(.665-.13*int(tine.get_meta("stage"))*amount),.095,float(tine.get_meta("z")))
	if posed:
		var movement: Vector3=base-last_position
		var distance:=Vector2(movement.x,movement.z).length()
		if distance>.00001 and distance<3:
			travel+=distance/.085
			for wheel in wheels:
				wheel.get_parent().rotation.y=atan2(movement.x,movement.z)
				wheel.rotation.x=travel
	last_position=base;posed=true

func set_enabled(value: bool) -> void:
	visible=value
	for body in bodies:body.collision_layer=32 if value else 0

func park() -> void:
	pose(Vector3(28,-1.635,0),Vector3(28,-1.635+.02,0),false,0)
