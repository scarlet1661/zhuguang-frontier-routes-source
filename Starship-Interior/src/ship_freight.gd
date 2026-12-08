extends Node3D
## Rigid folding rails, nested reach beams and pinned telescopic lift struts.
const H=preload("res://src/hangar_services.gd")
var platform: Node3D
var gate: Node3D
var guards: Node3D
var gate_frame: Node3D
var gate_base: MeshInstance3D
var threshold: MeshInstance3D
var guard_pivots: Array[Node3D]=[]
var guides: Array[MeshInstance3D]=[]
var links: Array[MeshInstance3D]=[]
var risers: Array[Node3D]=[]
var telescopes: Array[Array]=[]
var runners: Array[MeshInstance3D]=[]
var fixed_tracks: Array[MeshInstance3D]=[]
var carriages: Array[MeshInstance3D]=[]
var colliders: Array[StaticBody3D]=[]
var captured_height: float=H.FLOOR
var captured_gate:=0.0
var packing:=false
var reach:=1.0
var mast_fold:=1.0
var guard_fold:=1.0
var entry_gate: Node3D
var entry_open:=0.0

func setup(ship: Node3D) -> void:
	var lift:=Node3D.new();lift.name="CargoLift";add_child(lift)
	platform=Node3D.new();platform.name="Platform";platform.position.y=H.FLOOR;lift.add_child(platform)
	var a=preload("res://src/station_art.gd").new(ship,platform)
	H.block(a,Vector3(6.44,0,0),Vector3(1.64,.02,1.9),"floor",true).set_meta("lift_deck",true)
	for z in [-.88,.88]:H.block(a,Vector3(6.44,.014,z),Vector3(1.5,.008,.06),"ochre")
	guards=Node3D.new();guards.name="FoldingGuards";platform.add_child(guards)
	for side in [-1,1]:
		var pivot:=Node3D.new();pivot.name="SideRailHinge";pivot.position=Vector3(6.45,.04,side*.92);pivot.set_meta("side",side);guards.add_child(pivot);guard_pivots.append(pivot);a.root=pivot
		H.block(a,Vector3(0,1,0),Vector3(1.62,.055,.055),"trim",true).set_meta("lift_guard",true)
		for x in [-.77,.70]:H.block(a,Vector3(x,.5,0),Vector3(.055,1,.055),"trim",true)
	var outer:=Node3D.new();outer.name="EndRailHinge";outer.position=Vector3(7.15,.12,0);guards.add_child(outer);guard_pivots.append(outer);a.root=outer
	entry_gate=outer
	H.block(a,Vector3(0,1.13,0),Vector3(.055,.055,1.9),"trim",true)
	# Smaller moving posts telescope inside the existing end posts of the side rails.
	for z in [-.92,.92]:H.block(a,Vector3(0,.565,z),Vector3(.040,1.13,.040),"trim",true)
	gate=Node3D.new();gate.name="TransferGate";gate.position=Vector3(5.56,0,1.02);add_child(gate);a.root=gate
	for y in [.5,1.0]:H.block(a,Vector3(0,y,-1.02),Vector3(.065,.065,2.04),"trim",true)
	for z in [-.05,-1.99]:H.block(a,Vector3(0,.5,z),Vector3(.065,.96,.065),"trim",true)
	gate_frame=Node3D.new();gate_frame.name="GateFrameHinge";gate_frame.position=Vector3(5.56,0,0);add_child(gate_frame);a.root=gate_frame
	for z in [-1.08,1.08]:
		for stage in 3:
			var guide:=H.block(a,Vector3(0,.55,z),Vector3(.10-stage*.015,1.1,.10-stage*.015),"dark" if stage==0 else "trim",true)
			guide.set_meta("stage",stage);guides.append(guide)
	a.root=self
	# The low full-width beam keeps its mechanism role; cargo rolls over a separate narrow plate.
	gate_base=H.block(a,Vector3(5.56,-.13,0),Vector3(.075,.12,2.16),"dark")
	threshold=H.block(a,Vector3(5.535,-.015,0),Vector3(.166,.03,1.40),"dark",true)
	threshold.name="TransferThreshold"
	# Fixed fore/aft tracks stay attached to the ship; their carriage positions never float.
	a.root=get_parent()
	for x in [.65,1.95]:
		var track:=H.block(a,Vector3(x,-.23,1.35),Vector3(.12,.12,5.5),"dark")
		track.name="FreightBayTrack";fixed_tracks.append(track)
	a.root=self
	for x in [.65,1.95]:
		for side in [-1,1]:
			var shoe:=H.block(a,Vector3(x,-.34,side*1.30),Vector3(.20,.20,.24),"trim")
			shoe.name="TrackCarriage";shoe.set_meta("anchor_x",x);carriages.append(shoe)
	for side in [-1,1]:
		for stage in 4:
			var rail:=H.block(a,Vector3.ZERO,Vector3(1.7,.14-stage*.018,.14-stage*.018),"dark" if stage==0 else "trim")
			rail.name="ReachStage"+str(stage);rail.set_meta("stage",stage);rail.set_meta("side",side);runners.append(rail)
		var pivot:=Node3D.new();pivot.name="LiftMastHinge";pivot.position=Vector3(6.35,-.46,side*1.30);pivot.set_meta("side",side);add_child(pivot);risers.append(pivot);a.root=pivot
		H.block(a,Vector3(-.12,.48,0),Vector3(.08,.96,.10),"dark").name="RigidMast"
		H.block(a,Vector3(-.06,.96,0),Vector3(.20,.08,.10),"trim").name="RamPinCap"
		a.root=self
		var segments: Array=[]
		for stage in 8:
			var segment:=H.block(a,Vector3.ZERO,Vector3(.105-stage*.006,.105-stage*.006,.35),"dark" if stage==0 else "trim")
			segment.name="RamStage"+str(stage);segments.append(segment);links.append(segment)
		telescopes.append(segments)
		a.root=platform
		H.block(a,Vector3(6.55,.08,side*1.05),Vector3(.16,.08,.60),"dark").set_meta("ram_bracket",true)
		H.block(a,Vector3(6.475,.08,side*1.30),Vector3(.09,.08,.09),"trim").set_meta("sliding_shoe",true)
		a.root=self
	for body in find_children("*","StaticBody3D",true,false):
		body.set_meta("deployed_layer",body.collision_layer);colliders.append(body)
	refresh_supports(1)

func refresh_supports(_guard: float) -> void:
	# Lift the outer crossbar before the loaded pallet crosses; retain overlap in its sleeves.
	entry_gate.position.y=.12+.60*entry_open*guard_fold
	# Guides keep constant dimensions and overlap as the transfer gate rises.
	for guide in guides:guide.position.y=.55+maxf(0,gate.position.y)*float(guide.get_meta("stage"))*.5
	for i in risers.size():
		var pivot: Node3D=risers[i];var side: float=pivot.get_meta("side")
		pivot.rotation.x=lerpf(-side*PI*.5,0,mast_fold)
		var start: Vector3=to_local(pivot.to_global(Vector3(0,.96,0)))
		var end:=Vector3(6.475,platform.position.y+.08,side*1.30)
		var direction: Vector3=(end-start).normalized();var span: float=start.distance_to(end)
		for j in 8:
			var link: MeshInstance3D=telescopes[i][j]
			link.position=start+direction*(.175+(span-.35)*float(j)/7)
			link.look_at(to_global(link.position+direction),Vector3.RIGHT)
	for shoe in carriages:shoe.position.x=float(shoe.get_meta("anchor_x"))-position.x
	for rail in runners:
		var stage: int=rail.get_meta("stage")
		# Counter root translation for the socket; only nested stages extend outward.
		rail.position=Vector3(1.15+stage*1.45*reach-position.x,-.46,rail.get_meta("side")*1.30)

func pose(extension: float) -> void:
	if extension>=.9999:
		if packing:platform.position.y=captured_height;gate.position.y=captured_gate
		packing=false;position=Vector3.ZERO;reach=1;mast_fold=1;guard_fold=1
	else:
		if not packing:captured_height=platform.position.y;captured_gate=gate.position.y;packing=true
		var alignment:=smoothstep(.56,.64,extension)
		reach=smoothstep(.64,.76,extension)
		mast_fold=smoothstep(.76,.84,extension)
		var lower:=smoothstep(.84,.93,extension)
		guard_fold=smoothstep(.93,1,extension)
		position=Vector3(lerpf(-4.35,0,reach),0,lerpf(2.7,0,alignment))
		platform.position.y=lerpf(-.54,captured_height,lower)
		gate.position.y=lerpf(-.34,captured_gate,guard_fold)
	for pivot in guard_pivots:
		if pivot.has_meta("side"):pivot.rotation.x=lerpf(-float(pivot.get_meta("side"))*PI*.5,0,guard_fold)
		else:pivot.rotation.z=lerpf(PI*.5,0,guard_fold)
	gate.rotation.z=lerpf(-PI*.5,0,guard_fold)
	gate_frame.position.y=lerpf(-.34,0,guard_fold);gate_frame.rotation.z=gate.rotation.z
	gate_base.position.y=gate_frame.position.y-.13
	# Packed plate bottom rests on the original beam top; the plate stays clear of guides/struts.
	threshold.position.y=gate_frame.position.y-lerpf(.055,.015,guard_fold)
	refresh_supports(guard_fold)
	for body in colliders:
		var layer: int=body.get_meta("deployed_layer")
		body.collision_layer=layer if extension>=.9999 else layer&16
