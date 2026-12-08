extends RefCounted
## Metre-scale pressure shells, structural connections and service lighting.
## Pure geometry: navigation, docking collision and saved progress remain in flight.gd.
var s: Node3D
var root: Node3D
const Blockout = preload("res://src/station_blockout.gd")

func _init(ship: Node3D, parent: Node3D) -> void:
	s=ship;root=parent

static func palette(ship: Node3D) -> void:
	Blockout.palette(ship)
	for item in [["port_deck","414d50",.2,.78],["port_shell","858b87",.15,.67],["port_panel","687879",.12,.73],["port_dark","263237",.2,.72],["port_metal","667275",.7,.51],["port_mark","a17d44",.1,.76]]:
		ship.material(item[0],item[1],item[2],item[3])
	ship.material("port_glass","203e46",.45,.28)
	ship.material("port_warm","b5a282",.1,.6,.65)
	ship.material("port_cool","7aa6b0",.1,.6,.60)

func mesh(geometry: Mesh, at: Vector3, material: String) -> MeshInstance3D:
	var m:=MeshInstance3D.new();m.mesh=geometry;m.material_override=s.materials[material]
	root.add_child(m);m.position=at;m.layers=2|8 if Blockout.enabled() else 2;s.finish_mesh(m)
	return m

func box(at: Vector3, size: Vector3, mat: String) -> MeshInstance3D:
	var shape:=BoxMesh.new();shape.size=size
	return mesh(shape,at,mat)

func beam(a: Vector3,b: Vector3,width: float,mat: String="port_metal") -> void:
	var m:=box((a+b)*.5,Vector3(width,width,a.distance_to(b)),mat)
	m.look_at(root.to_global(b),Vector3.UP if absf((b-a).normalized().y)<.99 else Vector3.FORWARD)

func pipe(a: Vector3,b: Vector3,radius: float,mat: String="port_metal") -> void:
	var shape:=CylinderMesh.new();shape.top_radius=radius;shape.bottom_radius=radius
	shape.height=a.distance_to(b);shape.radial_segments=12
	var m:=mesh(shape,(a+b)*.5,mat);m.quaternion=Quaternion(Vector3.UP,(b-a).normalized())

func faces(polygons: Array, mat: String, interior: Vector3) -> MeshInstance3D:
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for original in polygons:
		var face: Array=original.duplicate()
		var normal: Vector3=(face[1]-face[0]).cross(face[2]-face[0]).normalized()
		var center:=Vector3.ZERO
		for point in face: center+=point/float(face.size())
		if normal.dot(center-interior)<0: face.reverse()
		for i in range(1,face.size()-1): s.cabin.tri(st,face[0],face[i],face[i+1])
	st.generate_tangents()
	return mesh(st.commit(),Vector3.ZERO,mat)

func deck(outline: Array, bottom: float, top: float, mat: String) -> void:
	var lower: Array=[];var upper: Array=[];var polys: Array=[]
	for p in outline:
		lower.append(Vector3(p.x,bottom,p.y));upper.append(Vector3(p.x,top,p.y))
	polys.append(lower);polys.append(upper)
	for i in outline.size():
		var j: int=(i+1)%outline.size();polys.append([lower[i],lower[j],upper[j],upper[i]])
	var center:=Vector3.ZERO
	for p in lower+upper: center+=p/float(lower.size()*2)
	faces(polys,mat,center)

func pressure_ring(x: float, width: float, bottom: float, top: float, z: float) -> Array:
	var shoulder: float=top-(top-bottom)*.36
	return [Vector3(x,bottom,z-width*.72),Vector3(x,bottom,z+width*.72),Vector3(x,bottom+.45,z+width),Vector3(x,shoulder,z+width),Vector3(x,top-.18,z+width*.58),Vector3(x,top,z),Vector3(x,top-.18,z-width*.58),Vector3(x,shoulder,z-width),Vector3(x,bottom+.45,z-width)]

func shell(profiles: Array,z: float,mat: String="port_shell") -> void:
	var rings: Array=[]
	for p in profiles: rings.append(pressure_ring(p[0],p[1],p[2],p[3],z))
	for k in range(rings.size()-1):
		var polys: Array=[];var center:=Vector3.ZERO
		for p in rings[k]+rings[k+1]: center+=p/18.0
		for i in 9:
			var j: int=(i+1)%9;polys.append([rings[k][i],rings[k][j],rings[k+1][j],rings[k+1][i]])
		faces(polys,mat,center)
	var mid: Vector3=(rings.front()[0]+rings.back()[4])*.5
	faces([rings.front(),rings.back()],mat,mid)

func rib(x: float,width: float,bottom: float,top: float,z: float,thickness: float=.12) -> void:
	var ring:=pressure_ring(x,width,bottom,top,z)
	for i in 9: beam(ring[i],ring[(i+1)%9],thickness)

func cladding(profiles: Array,z: float) -> void:
	# Serviceable panels follow the actual pressure shell, including tapered shoulders.
	for k in range(profiles.size()-1):
		var a: Array=profiles[k];var b: Array=profiles[k+1]
		var left:=pressure_ring(a[0],a[1],a[2],a[3],z)
		var right:=pressure_ring(b[0],b[1],b[2],b[3],z)
		var steps: int=maxi(1,int(ceil((b[0]-a[0])/2.4)))
		for j in steps:
			var t0: float=(j+.025)/steps;var t1: float=(j+.975)/steps
			for i in range(2,8):
				var v0: Vector3=left[i].lerp(right[i],t0);var v1: Vector3=left[i].lerp(right[i],t1)
				var v2: Vector3=left[i+1].lerp(right[i+1],t1);var v3: Vector3=left[i+1].lerp(right[i+1],t0)
				var normal: Vector3=(v1-v0).cross(v3-v0).normalized()
				if normal.dot((v0+v2)*.5-Vector3((a[0]+b[0])*.5,0,z))<0: normal=-normal
				var q: Array=[v0.lerp(v3,.025)+normal*.025,v1.lerp(v2,.025)+normal*.025,v2.lerp(v1,.025)+normal*.025,v3.lerp(v0,.025)+normal*.025]
				faces([q],"port_panel" if (j+k+i)%5==0 else "port_shell",Vector3((a[0]+b[0])*.5,0,z))

func port_sign(text: String,at: Vector3,yaw: float,pixel: float) -> Label3D:
	var label: Label3D=s.sign_text(text,at,28,Color("c2c7bf"),yaw)
	if label.get_parent()!=root: label.reparent(root,false)
	label.position=at
	label.pixel_size=pixel;label.layers=2
	return label

func lamp(at: Vector3,toward: Vector3,color: Color,energy: float,reach: float,angle: float,shadows: bool=true) -> void:
	var light:=SpotLight3D.new();root.add_child(light);light.position=at;light.look_at(root.to_global(toward))
	light.light_color=color;light.light_energy=energy;light.spot_range=reach;light.spot_angle=angle
	light.spot_attenuation=.7;light.light_cull_mask=2;light.shadow_enabled=shadows
	light.shadow_bias=.025;light.shadow_normal_bias=.25

func apron() -> void:
	if Blockout.enabled():
		Blockout.new(self).apron()
		return
	# A clipped landing raft; shallow surface plates stop before the perimeter bevel.
	var edge: Array=[Vector2(-7.2,-14.5),Vector2(7.2,-14.5),Vector2(10,-11.7),Vector2(10,11.7),Vector2(7.2,14.5),Vector2(-7.2,14.5),Vector2(-10,11.7),Vector2(-10,-11.7)]
	deck(edge,-2.52,-1.68,"port_dark")
	for x in [-6.75,-2.25,2.25,6.75]:
		for z in [-10,-5,0,5,10]:
			var cut:=.18
			var a:=Vector2(x-2.22,z-2.46);var b:=Vector2(x+2.22,z+2.46)
			deck([a+Vector2(cut,0),Vector2(b.x-cut,a.y),Vector2(b.x,a.y+cut),b-Vector2(0,cut),b-Vector2(cut,0),Vector2(a.x+cut,b.y),Vector2(a.x,b.y-cut),a+Vector2(0,cut)],-1.70,-1.64,"port_deck")
	for i in edge.size():
		var a: Vector2=edge[i];var b: Vector2=edge[(i+1)%edge.size()]
		beam(Vector3(a.x,-1.86,a.y),Vector3(b.x,-1.86,b.y),.18)
		beam(Vector3(a.x,-2.4,a.y),Vector3(b.x,-2.4,b.y),.16,"port_dark")
	# Lower transverse ribs resolve into the station-side service spine.
	for z in [-10,-5,0,5,10]:
		beam(Vector3(-8.8,-2.35,z),Vector3(12,-3.5,z),.28,"port_dark")
		for x in [-7,-3,1,5,9]:
			beam(Vector3(x,-2.45,z),Vector3(x+1.4,-3.1,z),.10)
	for side in [-1,1]:
		for z in [-11,-7,-3,3,7,11]:
			box(Vector3(side*9.22,-1.615,z),Vector3(.09,.035,.75),"port_cool")
			box(Vector3(side*9.35,-1.71,z),Vector3(.22,.22,1.2),"port_dark")
		for loc in [Vector2(1.8,-4.45),Vector2(3.7,8.25)]:
			for dz in [-.72,.72]: box(Vector3(side*loc.x,-1.631,loc.y+dz),Vector3(1.4,.009,.10),"port_mark")
			for dx in [-.66,.66]: box(Vector3(side*loc.x+dx,-1.631,loc.y),Vector3(.10,.009,1.44),"port_mark")
		# Angled masts with hoods keep light fixtures clear of the hull and approach.
		for z in [-10.8,10.8]:
			var base:=Vector3(side*9.65,-1.7,z);var elbow:=Vector3(side*9.45,4.7,z)
			var head:=Vector3(side*7.85,6.1,z)
			beam(base,elbow,.21,"port_dark");beam(elbow,head,.16)
			beam(base+Vector3(-side*.65,0,0),elbow-Vector3(0,1,0),.10)
			box(head,Vector3(.9,.18,.46),"port_dark")
			box(head-Vector3(0,.105,0),Vector3(.65,.025,.30),"port_warm")
			lamp(head-Vector3(0,.16,0),Vector3(side*1.5,-1.6,z*.27),Color("e6e4db"),2.8,27,57)
	# Apron equipment hangs below the edge, away from landing feet and crew.
	for z in [-7.5,7.5]:
		shell([[9.5,.65,-2.7,-1.8],[11,.90,-3.0,-1.7],[12.5,.65,-2.7,-1.8]],z,"port_metal")
		for offset in [-.24,.24]: pipe(Vector3(11,-2.1,z+offset),Vector3(17,-2.1,z+offset),.07)
	var pad=port_sign("K–01  /  LOGISTICS",Vector3(-7.5,-1.625,0),0,.025)
	pad.rotation=Vector3(-PI*.5,0,PI*.5)
	pad.rotation.z=-PI*.5
	terminal()

func terminal() -> void:
	# Low vaulted canopy grows into an inhabited pressure shell rather than a flat box.
	var profile: Array=[[17.95,3.35,-1.5,3.9],[20,5.6,-2.1,6.2],[25,5.9,-2.1,6.7],[30,5.35,-1.8,5.8],[34,3.6,-1.7,3.9]]
	shell(profile,0,"port_dark");cladding(profile,0)
	# Cradles carry the occupied pressure shell into the apron/service spine.
	for side in [-1,1]:
		beam(Vector3(10,-3,side*7.5),Vector3(34,-4,side*3),.32,"port_dark")
		beam(Vector3(18,-2.7,side*2.5),Vector3(34,-2.7,side*2.5),.24)
		for x in [20,26,32]:
			beam(Vector3(x,-1.8,side*2.5),Vector3(x,-4,side*3),.26)
			beam(Vector3(x,-4,side*3),Vector3(x+2,-2.2,side*2.5),.15,"port_dark")
	for p in [[20,5.68,-2.15,6.29],[25,5.98,-2.15,6.79],[30,5.43,-1.85,5.89]]: rib(p[0],p[1],p[2],p[3],0,.14)
	for side in [-1,1]:
		# Panoramic glass lies on the sloped shoulder, with opaque mullions and restrained interior light.
		for segment in [[20.35,24.65,5.621,5.879,6.235,6.665],[25.35,29.65,5.8615,5.3885,6.637,5.863]]:
			var a: float=segment[0];var b: float=segment[1]
			var wa: float=segment[2];var wb: float=segment[3]
			var ta: float=segment[4];var tb: float=segment[5]
			var ra:=pressure_ring(a,wa,-2.1,ta,0);var rb:=pressure_ring(b,wb,-2.1,tb,0)
			var q: Array=[ra[3].lerp(ra[4],.12),rb[3].lerp(rb[4],.12),rb[3].lerp(rb[4],.83),ra[3].lerp(ra[4],.83)]
			for i in q.size(): q[i]=Vector3(q[i].x,q[i].y+.055,side*(q[i].z+.055))
			faces([q],"port_glass",Vector3((a+b)*.5,0,0))
			for i in 4: beam(q[i],q[(i+1)%4],.075)
			for t in [.2,.4,.6,.8]:
				var foot: Vector3=q[0].lerp(q[1],t);var top: Vector3=q[3].lerp(q[2],t)
				beam(foot,top,.065,"port_dark")
				beam(foot.lerp(top,.72),foot.lerp(top,.83),.075,"port_warm")
		# A structural canopy covers only the pedestrian platform, never the ship.
		for x in [9.1,13.7,17.6]:
			beam(Vector3(x,0,side*4.25),Vector3(x,3.25,side*4.25),.12,"port_dark")
			beam(Vector3(x,3.25,side*4.25),Vector3(x,4.20,side*2.5),.12)
			beam(Vector3(x,4.2,side*2.5),Vector3(x,4.35,0),.10)
		for pair in [[9.1,13.7],[13.7,17.6]]:
			faces([[Vector3(pair[0],4.18,side*2.5),Vector3(pair[1],4.18,side*2.5),Vector3(pair[1],3.22,side*4.25),Vector3(pair[0],3.22,side*4.25)]],"port_dark",Vector3(13,1,0))
		beam(Vector3(9,3.21,side*4.23),Vector3(17.8,3.21,side*4.23),.045,"port_warm")
	box(Vector3(17.89,1.5,0),Vector3(.12,3,3.1),"port_dark")
	for side in [-1,1]:
		box(Vector3(17.81,1.45,side*.72),Vector3(.10,2.55,1.35),"port_metal")
		box(Vector3(17.74,2.2,side*.72),Vector3(.025,.45,.85),"port_glass")
		box(Vector3(17.72,1.1,side*.11),Vector3(.06,.35,.055),"port_metal")
	box(Vector3(17.74,3.28,0),Vector3(.08,.3,3),"port_dark")
	port_sign("PORT OPERATIONS  /  物流接驳",Vector3(17.68,3.29,0),-PI*.5,.0034)
	port_sign("站区暂未开放\n请转身返回登舰",Vector3(17.68,1.85,0),-PI*.5,.0036)
	lamp(Vector3(16,3.9,0),Vector3(11,0,0),Color("e5cfa6"),1.3,11,65)
	lamp(Vector3(16.4,3.1,0),Vector3(17.8,1.3,0),Color("e5d5bc"),.65,5,68)
	# Service manifold and small cargo staging cluster give the concourse a useful scale.
	for z in [-3.2,3.2]:
		for x in [14.4,15.8]:
			shell([[x-.5,.42,.05,.9],[x+.5,.42,.05,.9]],z,"port_dark")
			for dx in [-.32,.32]: box(Vector3(x+dx,.94,z),Vector3(.05,.045,.75),"port_mark")
	for z in [-2.1,2.1]: pipe(Vector3(30,-2,z),Vector3(39,-3,z-7),.16,"port_dark")

func tower(center: Vector3, levels: Array, mat: String) -> void:
	var rings: Array=[]
	for level in levels:
		var ring: Array=[]
		for i in 12:
			var angle: float=i*TAU/12;ring.append(center+Vector3(cos(angle)*level[1],level[0],sin(angle)*level[1]))
		rings.append(ring)
	for k in range(rings.size()-1):
		var polys: Array=[]
		for i in 12: polys.append([rings[k][i],rings[k][(i+1)%12],rings[k+1][(i+1)%12],rings[k+1][i]])
		faces(polys,mat,center+Vector3(0,(levels[k][0]+levels[k+1][0])*.5,0))
	faces([rings.front(),rings.back()],mat,center+Vector3(0,(levels.front()[0]+levels.back()[0])*.5,0))

func arc(center: Vector3, radius: float, start: float, end: float, thickness: float, depth: float, mat: String) -> void:
	var count: int=maxi(2,int(absf(end-start)*24))
	var rings: Array=[]
	for i in count+1:
		var angle: float=lerpf(start,end,float(i)/count)
		var r:=Vector3(cos(angle),sin(angle),0);var p: Vector3=center+r*radius
		rings.append([p-r*thickness+Vector3(0,0,-depth),p+r*thickness+Vector3(0,0,-depth),p+r*thickness+Vector3(0,0,depth),p-r*thickness+Vector3(0,0,depth)])
	var polys: Array=[]
	for k in count:
		var middle: Vector3=(rings[k][0]+rings[k+1][2])*.5
		var segment: Array=[]
		for i in 4: segment.append([rings[k][i],rings[k][(i+1)%4],rings[k+1][(i+1)%4],rings[k+1][i]])
		# Individual local normal references keep inner and outer curved walls correctly wound.
		for q in segment:
			var n: Vector3=(q[1]-q[0]).cross(q[2]-q[0]);var face_center: Vector3=(q[0]+q[1]+q[2]+q[3])*.25
			if n.dot(face_center-middle)<0: q.reverse()
			polys.append(q)
	# Use the same local segment centres for caps by appending separate final meshes.
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q in polys:
		s.cabin.tri(st,q[0],q[1],q[2]);s.cabin.tri(st,q[0],q[2],q[3])
	st.generate_tangents();mesh(st.commit(),Vector3.ZERO,mat)
	faces([rings.front(),rings.back()],mat,center+Vector3(cos((start+end)*.5),sin((start+end)*.5),0)*radius)

func orbital(id: String) -> void:
	if Blockout.enabled():
		Blockout.new(self).orbital(id)
		return
	var accent: String="port_cool" if id=="haven" else "port_warm"
	# A small manifold joins the local terminal to a triangulated cargo spine.
	var profile: Array=[[34,2.2,-3,2],[41,4,-4,6],[49,4.2,-4,8],[58,3.2,-4,5],[65,2,-4,1]]
	shell(profile,-13,"port_dark");cladding(profile,-13)
	for p in [profile[1],profile[2],profile[3]]: rib(p[0],p[1]+.07,p[2]-.04,p[3]+.06,-13,.14)
	var connector_a:=Vector3(30.8,.5,-3.2);var connector_b:=Vector3(37,.5,-13)
	pipe(connector_a,connector_b,1.3,"port_shell")
	for t in [.15,.5,.85]:
		var c: Vector3=connector_a.lerp(connector_b,t)
		var axis: Vector3=(connector_b-connector_a).normalized()
		pipe(c-axis*.12,c+axis*.12,1.42,"port_dark")
	for x in [41,49,58]:
		for side in [-1,1]:
			beam(Vector3(x,-3.6,-13+side*2),Vector3(x,-6,-13+side*3),.28)
	for x in [44,53]:
		tower(Vector3(x,-4,-23),[[0,2.5],[1,3],[12,3],[14,1.9]],"port_metal")
		pipe(Vector3(x,-3,-21),Vector3(x,-3,-15),.25,"port_dark")
	var spine: Array=[Vector3(32,-4,0),Vector3(65,-6,-22),Vector3(120,-8,-58),Vector3(190,-8,-112)]
	for i in range(spine.size()-1):
		var a: Vector3=spine[i];var b: Vector3=spine[i+1]
		for side in [-1,1]:
			beam(a+Vector3(0,0,side*3),b+Vector3(0,0,side*3),.65,"port_dark")
			beam(a+Vector3(0,-5,side*3),b+Vector3(0,-5,side*3),.50)
		for j in 7:
			var p: Vector3=a.lerp(b,j/7.0);var q: Vector3=a.lerp(b,(j+1)/7.0)
			for side in [-1,1]: beam(p+Vector3(0,0,side*3),q+Vector3(0,-5,side*3),.22)
			beam(p+Vector3(0,0,-3),p+Vector3(0,0,3),.22)
		pipe(a+Vector3(0,1,0),b+Vector3(0,1,0),.85,"port_metal")
	var center:=Vector3(210,25,-120)
	tower(center,[[-46,10],[-38,17],[-16,17],[-8,13],[27,13],[36,9],[50,7],[58,3]],"port_shell")
	for y in [-34,-12,16,34]: tower(center+Vector3(0,y,0),[[0,17.3],[1.6,17.3]],"port_dark")
	for level in [[-27,17],[-20,17],[0,13],[7,13],[23,13]]:
		for side in 12:
			var angle: float=(side+.5)*TAU/12
			var normal:=Vector3(cos(angle),0,sin(angle));var tangent:=Vector3(-sin(angle),0,cos(angle))
			var at: Vector3=center+normal*(level[1]*cos(PI/12)+.03)+Vector3(0,level[0],0)
			faces([[at-tangent*2-Vector3(0,.55,0),at+tangent*2-Vector3(0,.55,0),at+tangent*2+Vector3(0,.55,0),at-tangent*2+Vector3(0,.55,0)]],"port_glass",center+Vector3(0,level[0],0))
			beam(at-tangent*1.7+normal*.05,at-tangent*.5+normal*.05,.11,"port_warm" if side%3 else accent)
	# Segmented toroidal habitat: alternating occupied pressure arcs and exposed joints.
	for i in 12:
		var a: float=i*TAU/12
		arc(center,92,a+.016,a+TAU/12-.016,5.3,7.2,"port_shell" if i%3!=0 else "port_dark")
		for face_side in [-1,1]:
			arc(center+Vector3(0,0,face_side*7.23),92,a+.05,a+TAU/12-.05,.6,.03,"port_glass")
			for j in 5:
				var theta: float=a+.07+j*.08
				arc(center+Vector3(0,0,face_side*7.28),92,theta,theta+.035,.25,.025,accent)
		arc(center,92,a-.012,a+.012,5.15,6.8,"port_metal")
		for j in [1,2]:
			var seam: float=a+j*TAU/36
			arc(center,92,seam-.0012,seam+.0012,5.32,7.22,"port_dark")
		if i%2==0:
			var radial:=Vector3(cos(a),sin(a),0)
			for dz in [-3,3]: beam(center+radial*17+Vector3(0,0,dz),center+radial*86+Vector3(0,0,dz),.50,"port_dark")
			for r in [30,46,62,78]:
				var tangent:=Vector3(-sin(a),cos(a),0)
				beam(center+radial*r+Vector3(0,0,-3),center+radial*(r+12)+Vector3(0,0,3),.22)
				beam(center+radial*r-tangent*.8,center+radial*r+tangent*.8,.20)
	# Thin, framed radiator wings remain inside the existing station avoidance volume.
	for side in [-1,1]:
		for j in 4:
			var x: float=210+side*(55+j*15)
			box(Vector3(x,105,-151),Vector3(12,.32,36),"port_glass")
			for dz in [-18,18]: beam(Vector3(x-6,105,-151+dz),Vector3(x+6,105,-151+dz),.22)
			for dx in [-6,6]: beam(Vector3(x+dx,105,-169),Vector3(x+dx,105,-133),.20)
		beam(Vector3(210+side*8,75,-151),Vector3(210+side*100,105,-151),.55,"port_dark")
		beam(Vector3(210+side*8,75,-120),Vector3(210+side*8,75,-151),.55,"port_dark")
	# Sparse approach beacons show the clear flight corridor without giant glowing hoops.
	for z in [80,180,340]:
		for side in [-1,1]:
			beam(Vector3(side*13,-3,z),Vector3(side*13,3,z),.055,accent)
			beam(Vector3(side*13,-3,z),Vector3(side*10,-3,z),.055,accent)
	box(Vector3(43.08,8.5,-7.5),Vector3(.16,1.3,5.2),"port_dark")
	for z in [-9.5,-5.5]: beam(Vector3(43,7.85,z),Vector3(43,5.4,-10.5),.12)
	port_sign(("启明港 / 07" if id=="haven" else "远望站 / 02")+"\nORBITAL FREIGHT",Vector3(42.98,8.5,-7.5),-PI*.5,.012)
