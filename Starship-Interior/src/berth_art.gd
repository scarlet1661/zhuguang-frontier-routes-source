extends Node3D
## Visual mechanisms follow existing docking state; no new pilot commands or save fields.
var ship: Node3D
var legs: Array[Node3D]=[]
var doors: Array[MeshInstance3D]=[]
var deployed:=1.0
var target:=1.0
var initialized:=false

func setup(s: Node3D) -> void:
	ship=s;name="LandingMechanisms"
	for side in [-1,1]:
		for station in [Vector2(1.50,-5),Vector2(3.40,7.7)]:
			var hinge:=Vector3(side*station.x,-.55 if station.y<0 else -.90,station.y)
			# Recess, frame and split belly doors remain flush when travelling.
			var before: Array=s.get_children()+s.cabin.get_children()
			s.cabin.slab(hinge+Vector3(0,-.06,.32),Vector2(1.12,1.72),.10,.035,"cabin_edge")
			s.cabin.slab(hinge+Vector3(0,-.12,.32),Vector2(1.02,1.62),.045,.025,"recess")
			for panel in [-1,1]:
				var door: MeshInstance3D=s.cabin.slab(hinge+Vector3(panel*.26,-.15,.32),Vector2(.50,1.60),.055,.025,"navy")
				door.set_meta("closed",door.position);door.set_meta("side",side);door.set_meta("outer",panel==side);doors.append(door)
			for child in s.get_children()+s.cabin.get_children():
				if not child in before: child.reparent(self,true);s.exterior_layers(child)
			before=s.get_children()+s.cabin.get_children()
			# Telescopic oleo, offset drag brace, ankle and broad contact shoe.
			s.beam(hinge,hinge+Vector3(side*.14,-.46,.22),.14,"service_metal")
			s.beam(hinge+Vector3(side*.14,-.46,.22),hinge+Vector3(side*.30,-.78,.55),.075,"cabin_edge")
			s.beam(hinge+Vector3(0,-.04,.63),hinge+Vector3(side*.27,-.70,.50),.045,"service_metal")
			s.workbay.collar(hinge+Vector3(side*.14,-.44,.21),Vector3(side*.14,-.46,.22).normalized(),.12,.10,"cabin_accent")
			s.cabin.slab(hinge+Vector3(side*.30,-.83,.55),Vector2(.78,1.04),.13,.04,"cabin_slate")
			s.cabin.slab(hinge+Vector3(side*.30,-.915,.55),Vector2(.72,.98),.04,.025,"cabin_seal")
			var leg:=Node3D.new();add_child(leg);leg.position=hinge;leg.set_meta("hinge",hinge)
			for child in s.get_children()+s.cabin.get_children():
				if not child in before: child.reparent(leg,true);s.exterior_layers(child)
			# Different belly heights, same apron contact plane for all four shoes.
			leg.scale.y=(hinge.y+1.635)/.935
			legs.append(leg)

func set_target(landed: bool, instant: bool=false) -> void:
	target=1.0 if landed else 0.0
	if instant or not initialized:
		initialized=true;deployed=target;pose()

func _process(delta: float) -> void:
	if is_equal_approx(deployed,target): return
	deployed=move_toward(deployed,target,delta*.70)
	pose()

func pose() -> void:
	# Fold inside the belly before closing covers, so nothing hangs below the hull in cruise.
	var extension:=smoothstep(.15,.95,deployed)
	for leg in legs:
		leg.visible=deployed>.15
		leg.rotation.x=(1-extension)*PI*.46
		leg.position=leg.get_meta("hinge")+Vector3(0,(1-extension)*.28,0)
	for door in doors:
		var open:=smoothstep(0,.18,deployed)
		var outer: bool=door.get_meta("outer")
		door.position=door.get_meta("closed")+Vector3(-float(door.get_meta("side"))*(1.06 if outer else .54)*open,.03*open if outer else 0.0,0)

static func platform(s: Node3D) -> void:
	var art=preload("res://src/station_art.gd").new(s,s)
	art.apron()

static func boarding_link(s: Node3D) -> void:
	# Named group is duplicated for the second port and retracts away from the airlock.
	var before: Array=s.get_children()
	s.floor_tiles(3.3,9,-1.12,1.12)
	preload("res://src/airlock_art.gd").bridge_landing(s)
	var guide:=StandardMaterial3D.new()
	guide.albedo_color=Color("819b9e");guide.roughness=.78
	guide.emission_enabled=true;guide.emission=Color("89b2b5");guide.emission_energy_multiplier=.30
	for z in [-1.12,1.12]:
		s.rail(Vector3(3.9,0,z),Vector3(8,0,z))
		var channel: MeshInstance3D=s.box(Vector3(6.0,.045,z*.85),Vector3(4.4,.035,.065),"seal",false)
		channel.name="BridgeGuideChannel"
		for x in [4.8,6.9]:
			var lamp: MeshInstance3D=s.box(Vector3(x,.064,z*.85),Vector3(1.70,.008,.022),"cyan",false)
			lamp.material_override=guide
	for x in [3.75,4.7,5.65,6.6,7.55]:
		s.box(Vector3(x,-.22,0),Vector3(.08,.27,2.35),"trim",false)
	var bridge:=Node3D.new();bridge.name="TelescopicBridge";s.add_child(bridge);bridge.position=Vector3(8,0,0)
	for child in s.get_children():
		if child!=bridge and not child in before: child.reparent(bridge,true)
	# Separate departure board reads the actual flight state, with no extra interaction.
	var state: Label3D=s.sign_text("",Vector3(8.35,2.1,-1.4),24,Color("a5ddd0"),-PI*.5)
	state.name="BerthStatus";state.pixel_size=.007
