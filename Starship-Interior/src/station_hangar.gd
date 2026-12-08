extends Node3D
## Enclosed freight hall with ground parking and a recessed wall warehouse.
var game: Node3D
var port: String
var a: RefCounted
var leaves: Array[Node3D]=[]
var aperture:=0.0
var initialized:=false
var status: Label3D
var warehouse_door: Node3D
var warehouse_open:=0.0
const HALF_WIDTH:=24.0
const HALF_LENGTH:=48.0
const ROOF:=22.0

func setup(g: Node3D, id: String, factory: RefCounted) -> void:
	game=g;port=id;a=factory;name="FreightHangar"
	var old: Node3D=a.root;a.root=self
	# A continuous, thick shell around an actual empty room, not a solid station block.
	for side in [-1,1]:
		if side<0:
			block(Vector3(side*24.6,8.1,0),Vector3(1.2,19.6,96),"station_slate",true)
		else:
			for z in [-25.5,25.5]:block(Vector3(24.6,8.1,z),Vector3(1.2,19.6,45),"station_slate",true)
			# Leave a real vertical slot through the wall thickness for the warehouse leaf.
			block(Vector3(24.1,10.6,0),Vector3(.2,14.6,6),"station_slate",true)
			block(Vector3(24.85,10.6,0),Vector3(.7,14.6,6),"station_slate",true)
		# Folded shoulders carry the roof into the walls.
		var p: Array=[Vector3(side*24,17.9,-48),Vector3(side*18,22,-48),Vector3(side*18,22,48),Vector3(side*24,17.9,48)]
		var normal:=Vector3(-side,-1,0).normalized()
		var shoulder: MeshInstance3D=a.faces([p],"station_ivory",Vector3(side*30,30,0))
		var camera_body:=StaticBody3D.new();camera_body.collision_layer=16;camera_body.collision_mask=0
		shoulder.add_child(camera_body)
		var camera_shape:=CollisionShape3D.new();camera_shape.shape=shoulder.mesh.create_trimesh_shape()
		camera_shape.shape.backface_collision=true;camera_body.add_child(camera_shape)
		var outer: Array=[]
		for point in p:outer.append(point-normal*.65)
		a.faces([outer],"station_slate",Vector3.ZERO)
		# Close the existing shoulder thickness, including the narrow ridge beside the roof slab.
		var edge_faces: Array=[]
		for i in 4:
			var j: int=(i+1)%4;edge_faces.append([p[i],p[j],outer[j],outer[i]])
		var edges: MeshInstance3D=a.faces(edge_faces,"station_slate",(p[0]+p[2])*.5-normal*.325)
		edges.name="HangarShoulderEdgesLeft" if side<0 else "HangarShoulderEdgesRight"
		for z in [-36,-18,0,18,36]:
			if not (side>0 and z==0):a.beam(Vector3(side*23.7,-1.7,z),Vector3(side*23.7,17.8,z),.45,"station_dark")
			a.beam(Vector3(side*23.7,17.8,z),Vector3(side*17.8,21.7,z),.45,"station_dark")
		# Broad lower maintenance panels and one rail convey scale without greeble stacks.
		for z in [-35,-14,14,35]:
			block(Vector3(side*23.91,5,z),Vector3(.06,6.4,17),"station_enamel")
			block(Vector3(side*23.82,2.0,z),Vector3(.08,.16,17),"station_mark")
		block(Vector3(side*20,-1.626,0),Vector3(5,.012,94),"station_dark")
		block(Vector3(side*17.5,-1.618,0),Vector3(.12,.004,94),"station_mark")
	block(Vector3(0,22.55,0),Vector3(36,1.1,96),"station_ivory",true)
	# One ground plane meets all four landing shoes. No separate raised apron.
	block(Vector3(0,-2.235,0),Vector3(48,1.2,96),"station_deck",true).name="HangarFloor"
	for z in [-36,-18,0,18,36]:
		a.beam(Vector3(-18,21.65,z),Vector3(18,21.65,z),.5,"station_dark")
		for side in [-1,1]:
			block(Vector3(side*11,21.25,z),Vector3(9,.18,.6),"port_dark")
			block(Vector3(side*11,21.14,z),Vector3(8.6,.035,.38),"port_warm")
			if z in [-18,18]:a.lamp(Vector3(side*11,20.9,z),Vector3(side*4,0,z*.45),Color("e4dfcd"),4.2,43,62,true)
		block(Vector3(0,-1.627,z),Vector3(32,.008,.07),"station_dark")
	# Paired sliding pressure gates. The axial aperture is 28m wide and 16m high.
	for end in [-1,1]:
		for side in [-1,1]:
			block(Vector3(side*19,6.3,end*48),Vector3(10,16,1.4),"station_slate",true)
			block(Vector3(side*26.5,6.3,end*48),Vector3(5,16,1.7),"station_slate",true)
		block(Vector3(0,18.3,end*48),Vector3(48,8,1.4),"station_ivory",true)
		for side in [-1,1]:
			var leaf:=Node3D.new();add_child(leaf);leaf.position=Vector3(side*7,6.3,end*48)
			leaf.set_meta("side",side);leaf.set_meta("rest",leaf.position);leaves.append(leaf)
			a.root=leaf
			block(Vector3.ZERO,Vector3(14,16,.7),"station_dark",true)
			for strip in [-1,1]:
				block(Vector3(0,strip*5,0),Vector3(13.5,3.3,.78),"station_slate")
				block(Vector3(-side*6.75,0,strip*.42),Vector3(.12,14,.06),"station_mark")
			a.root=self
		for side in [-1,1]:
			block(Vector3(side*14.2,6.2,end*47.1),Vector3(.22,15.5,.28),"port_cool")
		var sign=a.port_sign("航道 / TRANSIT",Vector3(0,16.8,end*47.2),PI if end>0 else 0,.022)
		sign.double_sided=true
	status=a.port_sign(game.mission.Economy.PORT_NAMES[port]+" / 货运机库",Vector3(-23.8,7,0),PI*.5,.022)
	status.double_sided=true
	# Static work alcove, separate from the boarding route and the swept ship envelope.
	block(Vector3(-21,-.95,7),Vector3(4,1.4,10),"station_dark")
	block(Vector3(-21,-.2,7),Vector3(3.7,.12,9.5),"station_steel")
	for z in [4,10]:
		block(Vector3(-21,.65,z),Vector3(2.4,1.6,2.3),"station_enamel")
		block(Vector3(-21,1.48,z),Vector3(2.4,.06,2.3),"station_mark")
	preload("res://src/hangar_services.gd").warehouse(self)
	# The hall's side joins the existing core at x24; no separate floating building.
	var probe:=ReflectionProbe.new();probe.name="HangarReflection"
	probe.position=Vector3(0,8,0);probe.size=Vector3(48,28,96);probe.interior=true;probe.box_projection=true
	probe.cull_mask=8;probe.reflection_mask=2;probe.intensity=.65;probe.update_mode=ReflectionProbe.UPDATE_ONCE
	add_child(probe)
	# The camera must also hit the structural beams in front of the envelope.
	# Attach to each mesh so gate details keep moving with their leaves.
	for detail in find_children("*","MeshInstance3D",true,false):
		if not detail.mesh or detail.get_meta("floor_mark",false) or not detail.find_children("*","CollisionShape3D",true,false).is_empty():continue
		var body:=StaticBody3D.new();body.collision_layer=16;body.collision_mask=0
		detail.add_child(body)
		var collider:=CollisionShape3D.new();collider.shape=detail.mesh.create_trimesh_shape()
		collider.shape.backface_collision=true;body.add_child(collider)
	a.root=old
	update_gate(0,true)

func block(at: Vector3, size: Vector3, material: String, solid: bool=false) -> MeshInstance3D:
	var m: MeshInstance3D=a.box(at,size,material)
	m.layers=2|8
	m.set_meta("floor_mark",size.y<.05 and absf(at.y+1.635)<.06)
	if solid or (size.x>=1 and size.y>=1 and size.z>=1):
		var body:=StaticBody3D.new();body.collision_layer=17 if solid else 16;body.collision_mask=1 if solid else 0;m.add_child(body)
		var collider:=CollisionShape3D.new();var shape:=BoxShape3D.new();shape.size=size
		collider.shape=shape;body.add_child(collider)
	return m

func update_gate(delta: float, instant: bool=false) -> void:
	var local: Vector3=game.flight.space_position-game.mission.PORTS[port].point
	var open: bool=game.flight.dock!=port and local.length()<380
	var target:=1.0 if open else 0.0
	aperture=target if instant or not initialized else move_toward(aperture,target,delta*.8)
	initialized=true
	for leaf in leaves:leaf.position=leaf.get_meta("rest")+Vector3(float(leaf.get_meta("side"))*14.2*smoothstep(0,1,aperture),0,0)
	if is_instance_valid(warehouse_door):
		var handling: bool=is_instance_valid(game.cargo_handling) and game.cargo_handling.active and game.flight.dock==port
		var player_local: Vector3=to_local(game.player.global_position)
		# Presence sensor covers the doorway and room, so closing cannot trap a visitor.
		var occupied: bool=game.flight.dock==port and player_local.x>21.8 and absf(player_local.z)<3.65 and player_local.y<5.0
		var desired:=1.0 if handling or occupied else 0.0
		warehouse_open=desired if instant else move_toward(warehouse_open,desired,delta*1.8)
		warehouse_door.position.y=warehouse_open*5.5

static func camera_inside(pos: Vector3, origin: Vector3=Vector3(0,1,0)) -> Vector3:
	# Ray from ship centre. Never place the orbit camera behind a wall or below the deck.
	var ray:=pos-origin;var fraction:=1.0
	for axis in 3:
		if absf(ray[axis])<.0001:continue
		var boundary: float=Vector3(21,19,45)[axis] if ray[axis]>0 else Vector3(-21,-.4,-45)[axis]
		fraction=minf(fraction,(boundary-origin[axis])/ray[axis])
	return origin+ray*maxf(0,fraction)

static func obstructs(p: Vector3) -> bool:
	# Expanded fixed structure for the transport envelope. Flight remains on the central axis.
	if absf(p.z)>55 or absf(p.x)>32 or p.y>30 or p.y< -12:return false
	if absf(p.x)>17 or p.y>15 or p.y< -.3:return true
	return absf(p.z)>40 and (absf(p.x)>7.8 or p.y>8.0)
