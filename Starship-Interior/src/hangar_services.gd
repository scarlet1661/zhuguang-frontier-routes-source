extends RefCounted
## Original indoor handling facilities. Coordinates are station-local while parked.
const FLOOR: float=-1.635
const LIFT_X: float=6.35

static func receiving_position(slot: int) -> Vector3:
	return Vector3(25.5+2.0*(slot/2),FLOOR,-1.85 if slot%2==0 else 1.85)

static func block(a: RefCounted,at: Vector3,size: Vector3,mat: String,walk: bool=false) -> MeshInstance3D:
	var m: MeshInstance3D=a.box(at,size,mat);m.layers=2|8
	var body:=StaticBody3D.new();body.collision_layer=17 if walk else 16;body.collision_mask=0;m.add_child(body)
	var shape:=BoxShape3D.new();shape.size=size
	var collider:=CollisionShape3D.new();collider.shape=shape;body.add_child(collider)
	return m

static func rail(a: RefCounted,start: Vector3,end: Vector3) -> void:
	var m:=block(a,(start+end)*.5,Vector3(.065,.065,start.distance_to(end)),"station_steel",true)
	m.look_at(a.root.to_global(end),Vector3.UP)

static func boarding(ship: Node3D) -> Node3D:
	var root:=Node3D.new();root.name="IndoorBerth";ship.add_child(root)
	var state=ship.sign_text("",Vector3(8.6,.7,-4.7),22,Color("a5c2b7"),-PI*.5)
	state.name="BerthStatus";state.pixel_size=.004;state.reparent(root,true)
	return root

static func warehouse(h: Node3D) -> void:
	var a: RefCounted=h.a
	# Recessed storage room grows from the right wall into the original station core.
	h.block(Vector3(27.25,FLOOR-.30,0),Vector3(6.5,.6,6.2),"station_deck",true).name="WarehouseFloor"
	for side in [-1,1]:
		h.block(Vector3(27.25,1.5,side*3.15),Vector3(6.5,6.27,.3),"station_slate",true)
	h.block(Vector3(30.65,1.5,0),Vector3(.3,6.27,6.6),"station_slate",true)
	h.block(Vector3(27.65,4.8,0),Vector3(6.3,.33,6.6),"station_ivory",true)
	for side in [-1,1]:
		h.block(Vector3(23.99,.815,side*2.86),Vector3(.98,4.9,.48),"station_steel",true)
		# Recessed sealing return closes the running gap without touching the moving leaf.
		h.block(Vector3(24.465,.815,side*2.60),Vector3(.03,4.9,.07),"station_dark",true)
	# A real lintel and closed front/side/top pocket conceal the raised leaf.
	h.block(Vector3(23.87,3.23,0),Vector3(.66,.14,5.8),"station_dark",true).name="WarehouseLintel"
	h.block(Vector3(23.63,6.15,0),Vector3(.18,5.7,5.8),"station_slate",true).name="WarehousePocketFront"
	for z in [-2.75,2.75]:h.block(Vector3(23.99,6.15,z),Vector3(.98,5.7,.16),"station_steel",true).name="WarehousePocketSide"
	h.block(Vector3(23.99,9.09,0),Vector3(.98,.18,5.8),"station_steel",true).name="WarehousePocketCap"
	h.warehouse_door=Node3D.new();h.warehouse_door.name="WarehouseDoor";h.add_child(h.warehouse_door)
	a.root=h.warehouse_door
	h.block(Vector3(24.35,.815,0),Vector3(.12,4.9,5.2),"station_enamel",true)
	for y in [-.9,.7,2.3]:h.block(Vector3(24.27,y,0),Vector3(.035,.08,4.95),"station_dark")
	a.root=h
	a.port_sign("仓库 / CARGO",Vector3(23.525,3.94,0),-PI*.5,.015)
	a.lamp(Vector3(22.6,5,0),Vector3(15,FLOOR,0),Color("e6ddc5"),2.0,17,60)
	a.lamp(Vector3(27,4.4,0),Vector3(26,0,0),Color("ddd9c5"),1.7,8,65)
	# Actual receiving positions flank a clear central aisle. No decorative boxes
	# occupying the space into which the player's delivered cargo is transported.
	for slot in 5:
		var at: Vector3=receiving_position(slot)
		for edge in [-1,1]:
			h.block(at+Vector3(edge*.75,.008,0),Vector3(.05,.012,1.4),"station_mark")
			h.block(at+Vector3(0,.008,edge*.70),Vector3(1.5,.012,.05),"station_mark")
	# Floor markings only: no raised apron, concourse, masts or separate terminal.
	for z in [-1.35,1.35]:h.block(Vector3(16,FLOOR+.008,z),Vector3(14,.012,.08),"station_mark")
	for x in [-8.5,8.5]:
		h.block(Vector3(x,FLOOR+.007,0),Vector3(.08,.01,27),"station_mark")
	for z in [-13.5,13.5]:h.block(Vector3(0,FLOOR+.007,z),Vector3(17,.01,.08),"station_mark")
	for side in [-1,1]:
		for pad in [Vector2(1.8,-4.45),Vector2(3.7,8.25)]:
			for dz in [-.65,.65]:h.block(Vector3(side*pad.x,FLOOR+.008,pad.y+dz),Vector3(1.3,.012,.08),"station_mark")
