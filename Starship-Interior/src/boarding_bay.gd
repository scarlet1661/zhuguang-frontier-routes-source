extends Node3D
## Two formed belly leaves cut from the actual painted hull, not applique boxes.
## All vertices retain their original UV, colour and normal across the running seam.
const PIVOTS: Array[Vector3]=[Vector3(2.20,-.705,0),Vector3(2.20,-.775,0)]
const CUT: Array[Plane]=[Plane(Vector3.RIGHT,2.20),Plane(Vector3.DOWN,.025),Plane(Vector3.BACK,-1.49),Plane(Vector3.FORWARD,-1.49)]
var leaves: Array[Node3D]=[]
var opening:=0.0
var aperture_triangles:=0
var seam_probes: Array[Dictionary]=[]

func setup(ship: Node3D) -> void:
	for side in [-1,1]:
		var hinge:=Node3D.new();hinge.name="ForwardCover" if side<0 else "AftCover"
		hinge.position=PIVOTS[0 if side<0 else 1];add_child(hinge);leaves.append(hinge)
	var sources: Array[MeshInstance3D]=[]
	for m in ship.get_children():
		if m is MeshInstance3D and m.material_override is StandardMaterial3D and m.material_override.albedo_color.is_equal_approx(Color("45575e")):sources.append(m)
	for m in ship.get_node("HullArmor").get_children():
		if m is MeshInstance3D:sources.append(m)
	for m in sources:cut_mesh(m)
	# Short dark pin bosses sit on each leaf's own horizontal offset hinge.
	# Each axis is below its lowest shell edge; no inboard sweep into the fixed rim.
	var a=preload("res://src/station_art.gd").new(ship,self)
	for i in 2:
		for z in ([-1.30,-.22] if i==0 else [.22,1.30]):
			a.root=self
			a.pipe(PIVOTS[i]+Vector3(0,0,z-.04),PIVOTS[i]+Vector3(0,0,z+.04),.016,"dark")
			a.root=leaves[i]
			var bottom: float=lerpf(-.65,-.72,clampf((z+1.11)/2.22,0,1)) if z<=1.11 else lerpf(-.72,-.85,(z-1.11)/1.69)
			var height: float=bottom-PIVOTS[i].y
			var ear: MeshInstance3D=a.box(Vector3(.016,height*.5,z),Vector3(.016,height+.015,.06),"dark")
			ear.set_meta("hinge_ear",true);ear.set_meta("hinge_z",z);ear.set_meta("hinge_index",i)
	pose(1)

func vertex(arrays: Array,id: int) -> Dictionary:
	return {"p":arrays[Mesh.ARRAY_VERTEX][id],"n":arrays[Mesh.ARRAY_NORMAL][id],"uv":arrays[Mesh.ARRAY_TEX_UV][id] if arrays[Mesh.ARRAY_TEX_UV]!=null else Vector2.ZERO,"c":arrays[Mesh.ARRAY_COLOR][id] if arrays[Mesh.ARRAY_COLOR]!=null else Color(0,1,0,1)}

func clip(poly: Array,plane: Plane,inside: bool=true) -> Array:
	var result: Array=[]
	for i in poly.size():
		var a: Dictionary=poly[i];var b: Dictionary=poly[(i+1)%poly.size()]
		var da:=plane.distance_to(a.p);var db:=plane.distance_to(b.p)
		if (da>=0)==inside:result.append(a)
		if da*db<0:
			var t:=da/(da-db)
			result.append({"p":a.p.lerp(b.p,t),"n":a.n.lerp(b.n,t).normalized(),"uv":a.uv.lerp(b.uv,t),"c":a.c.lerp(b.c,t)})
	return result

func emit(st: SurfaceTool,poly: Array,offset: Vector3=Vector3.ZERO) -> int:
	var count:=0
	for i in range(1,poly.size()-1):
		if (poly[i].p-poly[0].p).cross(poly[i+1].p-poly[0].p).length_squared()<.0000000001:continue
		for v in [poly[0],poly[i],poly[i+1]]:
			st.set_normal(v.n);st.set_uv(v.uv);st.set_color(v.c);st.add_vertex(v.p-offset)
		count+=1
	return count

func emit_frame(st: SurfaceTool,poly: Array) -> int:
	# Small machined slots let the hinge ears pass through the compression seat.
	var pieces: Array=[poly]
	for z in [-1.30,-.22,.22,1.30]:
		var next: Array=[]
		for piece in pieces:
			var remaining: Array=piece
			for plane in [Plane(Vector3.LEFT,-2.26),Plane(Vector3.BACK,z-.06),Plane(Vector3.FORWARD,-z-.06)]:
				var outside:=clip(remaining,plane,false)
				if outside.size()>=3:next.append(outside)
				remaining=clip(remaining,plane)
		pieces=next
	var count:=0
	for piece in pieces:count+=emit(st,piece)
	return count

func cut_mesh(source: MeshInstance3D) -> void:
	var keep:=SurfaceTool.new();keep.begin(Mesh.PRIMITIVE_TRIANGLES)
	var structural: bool=source.material_override is ShaderMaterial and source.material_override.get_shader_parameter("exterior_finish")==true
	var backing: bool=source.material_override is StandardMaterial3D and source.material_override.albedo_color.is_equal_approx(Color("45575e"))
	var frame:=SurfaceTool.new();frame.begin(Mesh.PRIMITIVE_TRIANGLES)
	var frame_count:=0
	var covers: Array[SurfaceTool]=[];var seals: Array[SurfaceTool]=[]
	for i in 2:
		var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES);covers.append(st)
		st=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES);seals.append(st)
	var counts: Array[int]=[0,0];var seal_counts: Array[int]=[0,0];var kept:=0;var removed:=0
	for surface in source.mesh.get_surface_count():
		var arrays: Array=source.mesh.surface_get_arrays(surface)
		var ids=arrays[Mesh.ARRAY_INDEX];var indexed: bool=ids!=null and ids.size()>0
		var total: int=ids.size() if indexed else arrays[Mesh.ARRAY_VERTEX].size()
		for i in range(0,total,3):
			var poly: Array=[]
			for j in 3:poly.append(vertex(arrays,ids[i+j] if indexed else i+j))
			# A fixed 60 mm seal seat bridges both sides of the cut and remains when open.
			var seat: Array=poly
			for plane in CUT:seat=clip(seat,Plane(plane.normal,plane.d-(0 if plane.normal==Vector3.DOWN else .030)))
			for plane in CUT:
				var band:=clip(seat,Plane(plane.normal,plane.d+.030),false)
				var inset_band: Array=[]
				for v in band:
					var copy: Dictionary=v.duplicate();copy.p=v.p-v.n*.012;inset_band.append(copy)
				if structural:frame_count+=emit_frame(frame,inset_band)
				seat=clip(seat,Plane(plane.normal,plane.d+.030))
			for plane in CUT:
				kept+=emit(keep,clip(poly,plane,false));poly=clip(poly,plane)
				if poly.size()<3:break
			if poly.size()<3:continue
			removed+=1
			# Fixed shell cut edges also turn inward to the recessed compression seat.
			for k in poly.size():
				var a: Dictionary=poly[k];var b: Dictionary=poly[(k+1)%poly.size()]
				var boundary:=false
				for plane in CUT:boundary=boundary or (absf(plane.distance_to(a.p))<.0001 and absf(plane.distance_to(b.p))<.0001)
				if not boundary:continue
				for sample in [0.0,.25,.5,.75,1.0]:seam_probes.append({"p":a.p.lerp(b.p,sample),"n":a.n.lerp(b.n,sample).normalized()})
				var c: Dictionary=b.duplicate();var d: Dictionary=a.duplicate()
				c.p=b.p-b.n*.012;d.p=a.p-a.n*.012
				var wall: Array=[a.duplicate(),b.duplicate(),c,d]
				var n: Vector3=(d.p-a.p).cross(b.p-a.p).normalized()
				for v in wall:v.n=n
				if structural:frame_count+=emit_frame(frame,wall)
			for side in 2:
				var half:=clip(poly,Plane(Vector3.FORWARD if side==0 else Vector3.BACK,0))
				for k in half.size():
					var a: Dictionary=half[k];var b: Dictionary=half[(k+1)%half.size()]
					if absf(a.p.z)<.0001 and absf(b.p.z)<.0001:
						for sample in [0.0,.25,.5,.75,1.0]:seam_probes.append({"p":a.p.lerp(b.p,sample),"n":a.n.lerp(b.n,sample).normalized()})
				# A 12 mm central joint and 9 mm perimeter clearance expose a recessed seal.
				var inset: Array=half
				for plane in CUT:inset=clip(inset,Plane(plane.normal,plane.d+.009))
				inset=clip(inset,Plane(Vector3.FORWARD if side==0 else Vector3.BACK,.006))
				if structural:counts[side]+=emit(covers[side],inset,PIVOTS[side])
				# Turn the cut edge inward: the opening reveals formed plate thickness.
				for k in inset.size():
					var a: Dictionary=inset[k];var b: Dictionary=inset[(k+1)%inset.size()]
					var boundary:=false
					for plane in CUT+[Plane(Vector3.FORWARD if side==0 else Vector3.BACK,-.003)]:
						boundary=boundary or (absf(plane.distance_to(a.p)-.009)<.0001 and absf(plane.distance_to(b.p)-.009)<.0001)
					if not boundary:continue
					var c: Dictionary=b.duplicate();var d: Dictionary=a.duplicate()
					c.p=b.p-b.n*.006;d.p=a.p-a.n*.006
					var wall: Array=[a.duplicate(),b.duplicate(),c,d]
					var n: Vector3=(d.p-a.p).cross(b.p-a.p).normalized()
					for v in wall:v.n=n;v.c=Color(.12,1,0,1)
					if structural:counts[side]+=emit(covers[side],wall,PIVOTS[side])
				# Original structural backing is the inner face; do not offset it through the fixed seal seat.
				var recessed: Array=[]
				# A 4 mm stagger puts the backing joint behind the adjacent outer leaf,
				# rather than aligning two exact triangle edges with the visible seam.
				var lining:=clip(poly,Plane(Vector3.FORWARD if side==0 else Vector3.BACK,-.004 if side==0 else .004))
				for v in lining:
					var copy: Dictionary=v.duplicate();copy.p=v.p;recessed.append(copy)
				if backing:seal_counts[side]+=emit(seals[side],recessed,PIVOTS[side])
	if removed==0:return
	aperture_triangles+=removed
	if frame_count>0:
		frame.generate_tangents()
		var rim:=MeshInstance3D.new();rim.name="FixedCompressionSeat";rim.mesh=frame.commit();rim.layers=3;rim.set_meta("bay_seal",true);add_child(rim)
		var material:=StandardMaterial3D.new();material.albedo_color=Color("293a40");material.roughness=.82;material.cull_mode=BaseMaterial3D.CULL_DISABLED;rim.material_override=material
		var body:=StaticBody3D.new();body.collision_layer=17;body.collision_mask=0;rim.add_child(body)
		var shape:=CollisionShape3D.new();shape.shape=rim.mesh.create_trimesh_shape();shape.shape.backface_collision=true;body.add_child(shape)
	if kept>0:keep.generate_tangents();source.mesh=keep.commit()
	else:source.visible=false
	for i in 2:
		if counts[i]>0:
			covers[i].generate_tangents()
			var m:=MeshInstance3D.new();m.name="FormedSkin";m.mesh=covers[i].commit();m.material_override=source.material_override;m.layers=3;leaves[i].add_child(m)
			# Reproject the newly formed returns in the closed ship frame as well.
			preload("res://src/hull_surface.gd").map_exterior_uv(m,Transform3D(Basis.IDENTITY,PIVOTS[i]))
			var body:=StaticBody3D.new();body.collision_layer=17;body.collision_mask=0;m.add_child(body)
			var collider:=CollisionShape3D.new();collider.shape=m.mesh.create_trimesh_shape();collider.shape.backface_collision=true;body.add_child(collider)
		if seal_counts[i]>0:
			var m:=MeshInstance3D.new();m.name="RecessedSeal";m.mesh=seals[i].commit();m.layers=3;m.set_meta("bay_seal",true)
			var mat:=StandardMaterial3D.new();mat.albedo_color=Color("293a40");mat.roughness=.87;m.material_override=mat;leaves[i].add_child(m)

func pose(extension: float) -> void:
	opening=minf(smoothstep(0,.065,extension),smoothstep(.035,.10,extension))
	for i in leaves.size():leaves[i].rotation.z=deg_to_rad(-34)*smoothstep(0 if i==0 else .035,.065 if i==0 else .10,extension)

func mechanism_progress(extension: float) -> float:
	return clampf((extension-.10)/.90,0,1)
