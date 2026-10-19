extends Node3D
## Two rigid flights, an offset knee hinge and parallelogram handrails.
const H=preload("res://src/hangar_services.gd")
const FLOOR: float=H.FLOOR
const ANGLE: float=-0.598030921
const LENGTH: float=1.452000775
const DURATION: float=3.1
var bay: Node3D
var extension:=1.0
var freight: Node3D
var drawer: Node3D
var upper: Node3D
var knee: Node3D
var lower: Node3D
var steps: Array[Node3D]=[]
var rail_sets: Array[Dictionary]=[]
var back_rail: Node3D
var hinge_rams: Array[Array]=[]
var walk: StaticBody3D
var colliders: Array[StaticBody3D]=[]

func setup(ship: Node3D) -> void:
	drawer=Node3D.new();drawer.name="BoardingCassette";add_child(drawer)
	var a=preload("res://src/station_art.gd").new(ship,drawer)
	H.block(a,Vector3(4.465,-.025,0),Vector3(1.97,.05,2),"floor",true).name="BoardingLanding"
	for z in [-.83,.83]:H.block(a,Vector3(3.96,-.14,z),Vector3(2.95,.12,.13),"trim")
	a.root=self
	for z in [-.83,.83]:H.block(a,Vector3(2.15,-.14,z),Vector3(2.5,.16,.18),"dark").name="FixedCassetteSocket"
	upper=Node3D.new();upper.name="UpperFlight";drawer.add_child(upper)
	knee=Node3D.new();knee.name="KneeHinge";knee.position=Vector3(0,.18,-LENGTH);upper.add_child(knee)
	lower=Node3D.new();lower.name="LowerFlight";lower.position.y=-.18;knee.add_child(lower)
	for flight in [upper,lower]:
		a.root=flight
		for i in 5:
			var step:=Node3D.new();step.name="Tread"+str(i);flight.add_child(step);steps.append(step)
			step.position=Vector3(0,-i*.1635,-(i+.5)*.24).rotated(Vector3.RIGHT,-ANGLE)
			step.rotation.x=-ANGLE;a.root=step
			H.block(a,Vector3(0,-.0175,0),Vector3(1.20,.035,.235),"floor")
			H.block(a,Vector3(0,.004,-.105),Vector3(1.12,.008,.035),"ochre")
		a.root=flight
		for x in [-.65,.65]:
			H.block(a,Vector3(x,-.02,-(LENGTH-(.09 if flight==lower else 0))*.5),Vector3(.10,.08,LENGTH-(.09 if flight==lower else 0)),"dark").name="RigidStringer"
			var pivots: Array[Node3D]=[]
			for z in [-.03,-.55]:
				var pivot:=Node3D.new();pivot.position=Vector3(x,.025,z);flight.add_child(pivot);pivots.append(pivot);a.root=pivot
				H.block(a,Vector3(0,.4,0),Vector3(.055,.8,.055),"trim",true).name="RailLink"
				H.block(a,Vector3.ZERO,Vector3(.085,.085,.085),"dark").name="RailPin"
			a.root=flight
			var grip:=H.block(a,Vector3.ZERO,Vector3(.055,.055,.68),"trim",true)
			rail_sets.append({"pivots":pivots,"grip":grip,"x":x})
		a.root=flight
		for x in ([-.65,.65] if flight==upper else []):H.block(a,Vector3(x,.18,-LENGTH),Vector3(.08,.36,.10),"trim").name="HingeCheek"
	a.root=drawer
	for x in [4.15,5.45]:
		var segments: Array=[]
		for j in 3:
			var ram:=H.block(a,Vector3.ZERO,Vector3(.09-j*.018,.09-j*.018,.18),"dark" if j==0 else "trim")
			ram.set_meta("x",x);segments.append(ram)
		hinge_rams.append(segments)
	a.root=lower
	for x in [-.65,.65]:
		var pad:=H.block(a,Vector3(x,FLOOR+.04-FLOOR*.5,-3.35+2.2).rotated(Vector3.RIGHT,-ANGLE),Vector3(.14,.08,.18),"dark")
		pad.rotation.x=-ANGLE;pad.name="HeelPad"
	back_rail=Node3D.new();back_rail.name="LandingRailHinge";back_rail.position=Vector3(4.69,.04,.95);drawer.add_child(back_rail);a.root=back_rail
	H.block(a,Vector3(0,.85,0),Vector3(1.42,.055,.055),"trim",true)
	for x in [-.65,.65]:H.block(a,Vector3(x,.425,0),Vector3(.055,.85,.055),"trim",true)
	var points:=PackedVector3Array()
	for x in [4.2,5.4]:
		for pair in [Vector2(-3.4,FLOOR),Vector2(-1,0)]:
			points.append(Vector3(x,pair.y,pair.x));points.append(Vector3(x,pair.y-.20,pair.x))
	walk=StaticBody3D.new();walk.name="StairWalkSurface";walk.collision_layer=1;walk.collision_mask=0;drawer.add_child(walk)
	var slope:=ConvexPolygonShape3D.new();slope.points=points
	var shape:=CollisionShape3D.new();shape.shape=slope;walk.add_child(shape)
	for body in drawer.find_children("*","StaticBody3D",true,false):
		convex_walk_box(body)
		body.set_meta("deployed_layer",body.collision_layer);colliders.append(body)
	freight=preload("res://src/ship_freight.gd").new();freight.name="ShipFreight";add_child(freight);freight.setup(ship)
	bay=preload("res://src/boarding_bay.gd").new();bay.name="MechanismBay";add_child(bay)
	pose()

func convex_walk_box(body: StaticBody3D) -> void:
	# Keep the exact visible box volume; avoid capsule recovery locking on thin boxes.
	if not body.collision_layer&1:return
	for child in body.get_children():
		if not child is CollisionShape3D or not child.shape is BoxShape3D:continue
		var box: BoxShape3D=child.shape
		var points:=PackedVector3Array()
		for x in [-.5,.5]:
			for y in [-.5,.5]:
				for z in [-.5,.5]:points.append(box.size*Vector3(x,y,z))
		var convex:=ConvexPolygonShape3D.new();convex.points=points;convex.margin=box.margin
		child.shape=convex

func is_deployed() -> bool:
	return extension>=.9999

func update_deployment(parked: bool,delta: float,instant: bool=false) -> void:
	var desired:=1.0 if parked else 0.0
	var next:=desired if instant else move_toward(extension,desired,delta/DURATION)
	if is_equal_approx(next,extension):
		freight.pose(bay.mechanism_progress(extension));return
	if next>extension:freight.captured_height=FLOOR;freight.captured_gate=0
	extension=next;pose()

func pose() -> void:
	bay.pose(extension)
	var progress: float=bay.mechanism_progress(extension)
	freight.pose(progress)
	var out:=smoothstep(0,.18,progress)
	var swing:=smoothstep(.18,.34,progress)
	var unfold:=smoothstep(.34,.48,progress)
	var guard:=smoothstep(.48,.58,progress)
	drawer.position=Vector3(lerpf(-3.05,0,out),lerpf(-.08,0,smoothstep(.18,.20,progress)),0)
	upper.position=Vector3(4.8,lerpf(-.11,0,smoothstep(.65,1,swing))+.02*sin(PI*swing),-1-.12*sin(PI*swing))
	upper.rotation.x=lerpf(PI,TAU+ANGLE,swing)
	knee.rotation.x=lerpf(PI,0,unfold)
	for segments in hinge_rams:
		var x: float=segments[0].get_meta("x")
		var start:=Vector3(x,-.12,-.80);var end:=Vector3(x,upper.position.y,upper.position.z)
		var span: float=start.distance_to(end);var direction: Vector3=(end-start).normalized()
		for j in 3:
			segments[j].position=start+direction*(.09+(span-.18)*j*.5)
			segments[j].look_at(drawer.to_global(segments[j].position+direction),Vector3.RIGHT)
	for rail in rail_sets:
		var angle:=lerpf(-PI*.5,-ANGLE,guard)
		for pivot in rail.pivots:pivot.rotation.x=angle
		rail.grip.position=Vector3(rail.x,.025,-.29)+Vector3(0,.8,0).rotated(Vector3.RIGHT,angle)
	back_rail.rotation.x=lerpf(-PI*.5,0,guard)
	for body in colliders:
		var layer: int=body.get_meta("deployed_layer")
		body.collision_layer=layer if is_deployed() else layer&16
