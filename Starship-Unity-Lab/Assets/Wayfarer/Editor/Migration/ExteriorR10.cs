using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
using Wayfarer.Presentation;
using Object=UnityEngine.Object;

namespace Wayfarer.Editor
{
    // MAIN-118: fixed deliveries and isolated preflight; guarded r12 installation in partial file.
    public sealed partial class ExteriorR10
    {
        public static readonly ExteriorR10 R10=new ExteriorR10("r10","Assets/Wayfarer/Art/Exterior","../Starship-Interior/artifacts/exterior-plan-v114/p2/staging/","../Starship-Interior/artifacts/exterior-install-v118/",81,new[]{"13482715743dbdfee240229c4c291ca87b5f0193866b73af729a5270f9c379e0","a45cd2ffd2e6e8487f831a3b21299ece8fb4ef240877ae512eb457152e5695f5"});
        public static readonly ExteriorR10 R11=new ExteriorR10("r11","Assets/Wayfarer/Art/ExteriorReviewR11","../Starship-Interior/artifacts/exterior-plan-v114/p2/repair-r11/staging/","../Starship-Interior/artifacts/exterior-install-v118/r11/",85,new[]{"204898b4994a8b3ae2336deb1339859b878a59eb6546821f11e4583435b3a3e2","1a04786390c4e7a20f839f6a3661f250863de1caa00e58c34519e4795d879042"});
        public static readonly ExteriorR10 R12=new ExteriorR10("r12","Assets/Wayfarer/Art/ExteriorP2R12","../Starship-Interior/artifacts/exterior-plan-v114/p2/repair-r12/staging/","../Starship-Interior/artifacts/exterior-install-v118/r12/",89,new[]{"bd463bd15d32c11efcaff7a7deee77d19f3884a2f2206c83656a3577cfdadb76","4b0c012b41991933c5b9847c7f589242a371c93cf329981c4c846ca25bb0c015","b561a7d9ead9a369aa5abdeda80cec5999aeed6bfdedf3adb198ec7a8a6d9904","29db9cb9e7d4a5ebdd2bfa6911975c52d84ae0c6c6ee71b4a6b3a401bd9cfbc7"});
        readonly string Version,Folder,Source,Evidence;
        readonly int Replaced;
        readonly string[] Hashes;
        ExteriorR10(string version,string folder,string source,string evidence,int replaced,string[] hashes){Version=version;Folder=folder;Source=source;Evidence=evidence;Replaced=replaced;Hashes=hashes;}
        string[] Names=>Version=="r12"?new[]{"KestrelExterior.fbx","manifest.json","GearCover_n02135.fbx","GearCover_n02158.fbx"}:new[]{"KestrelExterior.fbx","manifest.json"};
        int MeshCount=>Version=="r12"?60:56;
        [Serializable] public class Attachment {public string fbx,parentSourceId,parentSourcePath;public float[] localPosition,localRotationEuler,localScale;public int triangles;}
        [Serializable] public class Plan:CorridorSample.Manifest {public string[] kept;public Attachment[] attachments;}
        static object V(Vector3 v)=>D.A(v.x,v.y,v.z);
        static string MovingId(MeshFilter m)=>m.name.StartsWith("GearCover_")?m.name:m.GetComponentInParent<ShipPart>()?.sourceId??m.name;
        internal static (Vector3[],int[]) LocalMesh(Mesh mesh)
        {
            using var data=MeshUtility.AcquireReadOnlyMeshData(mesh);using var vs=new Unity.Collections.NativeArray<Vector3>(data[0].vertexCount,Unity.Collections.Allocator.Temp);data[0].GetVertices(vs);var ix=new List<int>();
            for(int s=0;s<data[0].subMeshCount;s++){using var indices=new Unity.Collections.NativeArray<int>(data[0].GetSubMesh(s).indexCount,Unity.Collections.Allocator.Temp);data[0].GetIndices(indices,s);ix.AddRange(indices.ToArray());}
            return (vs.ToArray(),ix.ToArray());
        }
        static void Guard(string expected)
        {
            if(BackgroundBridge.BusyReason()!=null)throw new Exception(BackgroundBridge.BusyReason());
            if(string.IsNullOrEmpty(expected)||!string.Equals(expected,BackgroundBridge.Hash(LabBuild.Prefab),StringComparison.OrdinalIgnoreCase))throw new Exception("Stale ship prefab hash");
            if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(LabBuild.Prefab)))throw new Exception("Unsaved ship prefab");
        }
        public string Stage(string expected)
        {
            Guard(expected);Directory.CreateDirectory(Evidence);
            for(int i=0;i<Names.Length;i++)if(BackgroundBridge.Hash(Source+Names[i])!=Hashes[i])throw new Exception("r10 delivery changed: "+Names[i]);
            if(Directory.Exists(Folder))throw new Exception("Exterior directory already exists; do not replace authored assets");
            string backup=Evidence+"before";Directory.CreateDirectory(backup);
            if(!File.Exists(backup+"/Kestrel.prefab")){File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");}
            // New files only; pair and importer settings exist before importing resumes.
            AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
            try{
                Directory.CreateDirectory(Folder);
                for(int i=0;i<Names.Length;i++)File.Copy(Source+Names[i],Folder+"/"+Names[i]);
                foreach(var name in Names.Where(n=>n.EndsWith(".fbx"))){string meta=File.ReadAllText(CorridorSample.Folder+"/CorridorSample.fbx.meta");
                meta=System.Text.RegularExpressions.Regex.Replace(meta,@"(?m)^guid: .*", "guid: "+Guid.NewGuid().ToString("N"));
                File.WriteAllText(Folder+"/"+name+".meta",meta);}
            }finally{try{AssetDatabase.StopAssetEditing();}finally{AssetDatabase.AllowAutoRefresh();}}
            File.WriteAllText(Evidence+"stage.json",GameJson.Serialize(D.M("sourceHashes",Hashes,"prefabUnchanged",string.Equals(BackgroundBridge.Hash(LabBuild.Prefab),expected,StringComparison.OrdinalIgnoreCase),"installedInGame",false)));
            return Version+" pair staged for isolated verification; game prefab unchanged";
        }
        public GameObject Assemble(Transform ship,List<Material> owned)
        {
            for(int i=0;i<Names.Length;i++)if(BackgroundBridge.Hash(Folder+"/"+Names[i])!=Hashes[i])throw new Exception("Staged r10 pair changed: "+Names[i]);
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Folder+"/manifest.json"));
            if(plan.meshCount!=MeshCount||plan.replaced.Length!=Replaced||plan.kept.Length!=190-Replaced||plan.replaced.Intersect(plan.kept).Any())throw new Exception("Unexpected "+Version+" manifest");
            var parts=ship.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
            foreach(string id in plan.replaced.Concat(plan.kept))if(!parts.ContainsKey(id)||!parts[id].GetComponent<MeshRenderer>())throw new Exception("Missing source renderer "+id);
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"/KestrelExterior.fbx");if(!asset)throw new Exception(Version+" FBX not imported; refresh_assets before verification");
            var model=(GameObject)PrefabUtility.InstantiatePrefab(asset,ship);model.name="ExteriorP2";model.transform.localRotation=Quaternion.Euler(0,180,0);
            var anchors=model.GetComponentsInChildren<Transform>(true).Where(t=>t.name.StartsWith("Calibration_")).ToArray();
            // The delivery's actual marker names are checked, never inferred from geometry bounds.
            var expected=new Dictionary<string,Vector3>{{"Calibration_origin",Vector3.zero},{"Calibration_x1",Vector3.right},{"Calibration_y1",Vector3.up},{"Calibration_z1",Vector3.forward}};
            if(anchors.Length!=4)throw new Exception("Expected four calibration anchors: "+string.Join(",",anchors.Select(t=>t.name)));
            foreach(var t in anchors)if(!expected.ContainsKey(t.name)||Vector3.Distance(ship.InverseTransformPoint(t.position),expected[t.name])>.001f)throw new Exception("Calibration failed: "+t.name+" "+ship.InverseTransformPoint(t.position));
            if(model.GetComponentsInChildren<MeshRenderer>().Length!=MeshCount||model.GetComponentsInChildren<Collider>(true).Length!=0)throw new Exception("Unexpected exterior model components");
            var shader=Shader.Find("Wayfarer/Industrial Finish");if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Industrial shader unavailable");
            var grain=parts["n01796"].GetComponent<MeshRenderer>().sharedMaterial.GetTexture("_Detail");
            if(!grain)throw new Exception("Existing hull surface grain missing");
            var mats=new Dictionary<string,Material>();
            foreach(var f in plan.materials){var m=new Material(shader){name=f.name,color=new Color(f.color[0],f.color[1],f.color[2],1)};m.SetFloat("_Metallic",f.metallic);m.SetFloat("_Glossiness",1-f.roughness);m.SetTexture("_Detail",grain);mats.Add(f.name,m);owned.Add(m);}
            foreach(var r in model.GetComponentsInChildren<MeshRenderer>())r.sharedMaterials=r.sharedMaterials.Select(m=>mats[m.name]).ToArray();
            foreach(string id in plan.replaced)parts[id].GetComponent<MeshRenderer>().enabled=false;
            if(Version=="r12"){
                if(plan.attachments==null||plan.attachments.Length!=2)throw new Exception("Expected two gear covers");
                foreach(var a in plan.attachments){
                    if(!new[]{"n02135","n02158"}.Contains(a.parentSourceId)||a.fbx!="GearCover_"+a.parentSourceId+".fbx"||a.triangles!=68)throw new Exception("Invalid cover contract");
                    if(!a.localPosition.SequenceEqual(new float[]{0,0,0})||!a.localRotationEuler.SequenceEqual(new float[]{0,180,0})||!a.localScale.SequenceEqual(new float[]{1,1,1}))throw new Exception("Unexpected cover transform");
                    var parent=parts[a.parentSourceId];if(parent.sourcePath!=a.parentSourcePath)throw new Exception("Cover parent changed");
                    var coverAsset=AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"/"+a.fbx);if(!coverAsset)throw new Exception("Cover not imported");
                    var cover=(GameObject)PrefabUtility.InstantiatePrefab(coverAsset,parent.transform);cover.name="GearCover_"+a.parentSourceId;cover.transform.localPosition=Vector3.zero;cover.transform.localRotation=Quaternion.Euler(0,180,0);cover.transform.localScale=Vector3.one;
                    var marks=cover.GetComponentsInChildren<Transform>(true).Where(t=>t.name.StartsWith("CoverCal_")).ToArray();
                    if(marks.Length!=4||cover.GetComponentsInChildren<MeshRenderer>().Length!=1||cover.GetComponentsInChildren<Collider>(true).Length!=0)throw new Exception("Unexpected cover components");
                    foreach(var mark in marks){string suffix=mark.name.Split('_').Last();var p=suffix=="origin"?Vector3.zero:suffix=="x1"?Vector3.right:suffix=="y1"?Vector3.up:suffix=="z1"?Vector3.forward:Vector3.positiveInfinity;if(Vector3.Distance(parent.transform.InverseTransformPoint(mark.position),p)>.001f)throw new Exception("Cover calibration failed "+mark.name);}
                    foreach(var mr in cover.GetComponentsInChildren<MeshRenderer>())mr.sharedMaterials=Enumerable.Repeat(parent.GetComponent<MeshRenderer>().sharedMaterial,mr.sharedMaterials.Length).ToArray();
                }
            }
            return model;
        }
        sealed class Surface
        {
            public string name;public Vector3[] vertices;public int[] triangles;public MeshCollider collider;public Bounds bounds;
        }
        static List<Surface> ProbeSurfaces(GameObject model,List<Mesh> owned,IEnumerable<MeshFilter> selected=null)
        {
            var surfaces=new List<Surface>();
            foreach(var mf in selected??model.GetComponentsInChildren<MeshFilter>()){
                // A read-only editor snapshot works even when the FBX is not runtime-readable.
                using var data=MeshUtility.AcquireReadOnlyMeshData(mf.sharedMesh);
                using var vs=new Unity.Collections.NativeArray<Vector3>(data[0].vertexCount,Unity.Collections.Allocator.Temp);data[0].GetVertices(vs);
                var vertices=vs.ToArray().Select(mf.transform.TransformPoint).ToArray();var indices=new List<int>();
                for(int s=0;s<data[0].subMeshCount;s++){using var ix=new Unity.Collections.NativeArray<int>(data[0].GetSubMesh(s).indexCount,Unity.Collections.Allocator.Temp);data[0].GetIndices(ix,s);indices.AddRange(ix.ToArray());}
                var mesh=new Mesh{name="r10 audit "+mf.name,indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};mesh.vertices=vertices;mesh.triangles=indices.ToArray();mesh.RecalculateBounds();owned.Add(mesh);
                var go=new GameObject("Surface probe "+mf.name);SceneManager.MoveGameObjectToScene(go,model.scene);go.layer=30;
                var c=go.AddComponent<MeshCollider>();c.sharedMesh=mesh;
                surfaces.Add(new Surface{name=mf.name,vertices=vertices,triangles=indices.ToArray(),collider=c,bounds=mesh.bounds});
            }return surfaces;
        }
        static void CollisionCandidate(Transform ship,GameObject model,List<Mesh> owned)
        {
            // Replace ONLY the two exterior skins in the disposable fixture. Existing wall/floor,
            // glass, engine, interaction and animated colliders remain authored and untouched.
            var sources=model.GetComponentsInChildren<MeshFilter>();
            var fairing=new HashSet<string>{"Hull_PowerShoulder_P","Hull_PowerShoulder_S","Hull_EngineCowl_P","Hull_EngineCowl_S","Hull_CowlExitRing_P","Hull_CowlExitRing_S","Hull_NacelleLip_P","Hull_NacelleLip_S","Hull_Keel","Hull_GearPod_P","Hull_GearPod_S","Hull_DoorBrow","Bay_RearBlock_P","Bay_RearBlock_S","Bay_RearDoorRails_P","Bay_RearDoorRails_S"};
            foreach(string group in new[]{"Shell","Fairing"}){
                var part=ship.GetComponentsInChildren<ShipPart>(true).Single(p=>p.sourcePath=="ExteriorHullCollision/"+group+"/FixedSkin");
                var collider=part.GetComponent<MeshCollider>();if(!collider||collider.convex)throw new Exception("Unexpected old hollow skin "+group);
                var selected=sources.Where(m=>group=="Shell"?(m.name=="Hull_Main"||m.name.StartsWith("Cockpit_")):fairing.Contains(m.name)).ToArray();
                if(selected.Length!=(group=="Shell"?16:sources.Length==60?16:12))throw new Exception("Collision input missing: "+group+" "+selected.Length);
                if(group=="Fairing"){
                    // Each rail mesh contains two separate bevelled solid bars. They
                    // are not hollow cabin skins; reverse closed meshes cancel contacts
                    // when a probe spans both sides of their 30 mm thickness.
                    foreach(var rail in selected.Where(m=>m.name.StartsWith("Bay_RearDoorRails_"))){
                        var (rv,ri)=LocalMesh(rail.sharedMesh);
                        var points=rv.Select(v=>part.transform.InverseTransformPoint(rail.transform.TransformPoint(v))).ToArray();
                        for(int bar=0;bar<2;bar++){
                            var vertexIds=Enumerable.Range(0,points.Length).Where(i=>bar==0?points[i].z< -8:points[i].z> -8).ToArray();if(vertexIds.Length<8)throw new Exception("Rail bar input missing");
                            var remap=vertexIds.Select((v,i)=>(v,i)).ToDictionary(p=>p.v,p=>p.i);var triangles=new List<int>();
                            for(int i=0;i<ri.Length;i+=3){int hits=Enumerable.Range(0,3).Count(j=>remap.ContainsKey(ri[i+j]));if(hits!=0&&hits!=3)throw new Exception("Rail components joined unexpectedly");if(hits==3)for(int j=0;j<3;j++)triangles.Add(remap[ri[i+j]]);}
                            var mesh=new Mesh{name="exterior solid "+rail.name+" "+bar};mesh.vertices=vertexIds.Select(i=>points[i]).ToArray();mesh.triangles=triangles.ToArray();mesh.RecalculateBounds();owned.Add(mesh);
                            if(triangles.Count!=44*3)throw new Exception("Unexpected bevelled rail topology");
                            var child=new GameObject("Collision solid "+rail.name+" "+bar);child.transform.SetParent(part.transform,false);child.layer=part.gameObject.layer;
                            var solid=child.AddComponent<MeshCollider>();solid.convex=true;solid.sharedMesh=mesh;solid.sharedMaterial=collider.sharedMaterial;
                        }
                    }
                    selected=selected.Where(m=>!m.name.StartsWith("Bay_RearDoorRails_")).ToArray();
                }
                // Keep intersecting fairing solids in separate contact meshes. Concatenating opposite
                // surfaces 20-30 mm apart loses reverse contact in PhysX at the cowl exit ring.
                var chunks=group=="Fairing"?selected.Select(m=>new[]{m}).ToArray():new[]{selected};
                for(int piece=0;piece<chunks.Length;piece++){
                var target=collider;
                if(piece>0){var child=new GameObject("Collision piece "+chunks[piece][0].name);child.transform.SetParent(part.transform,false);child.layer=part.gameObject.layer;target=child.AddComponent<MeshCollider>();target.sharedMaterial=collider.sharedMaterial;target.cookingOptions=collider.cookingOptions;}
                var vertices=new List<Vector3>();var indices=new List<int>();
                foreach(var mf in chunks[piece]){
                    using var data=MeshUtility.AcquireReadOnlyMeshData(mf.sharedMesh);
                    using var vs=new Unity.Collections.NativeArray<Vector3>(data[0].vertexCount,Unity.Collections.Allocator.Temp);data[0].GetVertices(vs);
                    int start=vertices.Count;vertices.AddRange(vs.ToArray().Select(v=>part.transform.InverseTransformPoint(mf.transform.TransformPoint(v))));
                    for(int s=0;s<data[0].subMeshCount;s++){using var ix=new Unity.Collections.NativeArray<int>(data[0].GetSubMesh(s).indexCount,Unity.Collections.Allocator.Temp);data[0].GetIndices(ix,s);indices.AddRange(ix.ToArray().Select(i=>i+start));}
                }
                var mesh=new Mesh{name="exterior candidate "+group+" "+chunks[piece][0].name,indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};mesh.vertices=vertices.ToArray();mesh.triangles=indices.ToArray();mesh.RecalculateBounds();owned.Add(mesh);target.sharedMesh=mesh;
                // Bind creates transient reversed faces in fixtures/player, never in saved assets.
                if(piece>0)target.gameObject.AddComponent<InnerHullCollision>();
                }
            }
        }
        static List<object> Sweep(GameRoot root,List<Surface> surfaces,string motionPath=null)
        {
            var groups=new Dictionary<string,Dictionary<string,object>>();var mechanism=root.Mechanism;
            var gearIds=new[]{"n02137","n02148","n02159","n02170","n02135","n02136","n02146","n02147","n02157","n02158","n02168","n02169"};
            var gears=gearIds.Select(id=>mechanism.Resolve(id)).ToArray();if(gears.Any(t=>!t))throw new Exception("Gear binding missing");
            var mfs=gears.SelectMany(t=>t.GetComponentsInChildren<MeshFilter>(true)).Distinct().ToArray();
            var cached=mfs.ToDictionary(m=>m,m=>LocalMesh(m.sharedMesh));
            var posesExport=new List<object>();
            // Pose exactly via production Tick (including activation threshold), no guessed rotation sign.
            foreach(bool retract in new[]{true,false}){
                mechanism.SetLanding(retract,true);mechanism.SetLanding(!retract);
                for(int step=0;step<=64;step++){
                    if(step>0)mechanism.Tick(1f/(.7f*64));Physics.SyncTransforms();
                    if(motionPath!=null)posesExport.Add(D.M("retract",retract,"step",step,"extension",mechanism.LandingExtension,"meshes",mfs.Select(m=>(object)D.M("id",MovingId(m),"active",m.gameObject.activeInHierarchy,"matrixColumns",Enumerable.Range(0,4).Select(c=>(object)D.A(m.transform.localToWorldMatrix[0,c],m.transform.localToWorldMatrix[1,c],m.transform.localToWorldMatrix[2,c],m.transform.localToWorldMatrix[3,c])).ToList())).ToList()));
                    foreach(var mf in mfs){var r=mf.GetComponent<Renderer>();if(!mf.gameObject.activeInHierarchy||!r||!r.enabled)continue;
                        var (verts,tri)=cached[mf];var world=verts.Select(mf.transform.TransformPoint).ToArray();var edges=new HashSet<ulong>();
                        for(int i=0;i<tri.Length;i+=3)for(int edge=0;edge<3;edge++){
                            int a=tri[i+edge],b=tri[i+(edge+1)%3];ulong key=((ulong)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);if(!edges.Add(key))continue;
                            var d=world[b]-world[a];float len=d.magnitude;if(len<.002f)continue;d/=len;
                            var bounds=new Bounds(world[a],Vector3.zero);bounds.Encapsulate(world[b]);bounds.Expand(.0001f);
                            foreach(var s in surfaces){if(!s.bounds.Intersects(bounds))continue;
                                // Both directions cover both face orientations without mutating global backface settings.
                                RaycastHit hit;if(!s.collider.Raycast(new Ray(world[a]+d*.0005f,d),out hit,len-.001f)&&!s.collider.Raycast(new Ray(world[b]-d*.0005f,-d),out hit,len-.001f))continue;
                                string id=MovingId(mf);string pair=id+" / "+s.name;
                                if(!groups.TryGetValue(pair,out var row)){row=D.M("pair",pair,"edgeCrossings",0,"examples",new List<object>(),"poses",new Dictionary<string,object>());groups.Add(pair,row);}
                                row["edgeCrossings"]=(int)row["edgeCrossings"]+1;var examples=(List<object>)row["examples"];if(examples.Count<8)examples.Add(D.M("retract",retract,"step",step,"extension",mechanism.LandingExtension,"point",V(hit.point),"movingNode",mf.name));
                                var poses=(Dictionary<string,object>)row["poses"];string pose=(retract?"retract-":"deploy-")+step;
                                if(!poses.ContainsKey(pose))poses[pose]=D.M("extension",mechanism.LandingExtension,"point",V(hit.point),"movingNode",mf.name);
                            }
                        }
                    }
                }
            }
            if(motionPath!=null)File.WriteAllText(motionPath,GameJson.Serialize(D.M("axes","Unity world x right, y up, z bow; metres","productionSource","Runtime/Presentation/ShipPresentation.cs LandingPose/Tick","meshes",mfs.Select(m=>(object)D.M("id",MovingId(m),"vertices",cached[m].Item1.Select(V).ToList(),"triangles",cached[m].Item2)).ToList(),"poses",posesExport)));
            return groups.Values.Cast<object>().ToList();
        }
        public string Envelope(string expected)
        {
            Guard(expected);var materials=new List<Material>();
            try{return EnvelopeVerification.Run(ship=>Assemble(ship,materials));}finally{foreach(var m in materials)Object.DestroyImmediate(m);}
        }
        public string Presentation(string expected)
        {
            Guard(expected);var materials=new List<Material>();
            try{return PresentationVerification.Run(ship=>Assemble(ship,materials));}finally{foreach(var m in materials)Object.DestroyImmediate(m);}
        }
        public string CollisionPresentation(string expected)
        {
            Guard(expected);var materials=new List<Material>();var meshes=new List<Mesh>();
            try{bool known=false;string report=PresentationVerification.Run(ship=>{var model=Assemble(ship,materials);CollisionCandidate(ship,model,meshes);known=KnownContactRegression(ship);});if(!known)throw new Exception("Known cowl reverse contact regression failed; sampled report: "+report);return report;}
            finally{foreach(var m in materials)Object.DestroyImmediate(m);foreach(var m in meshes)Object.DestroyImmediate(m);}
        }
        bool KnownContactRegression(Transform ship)
        {
            // Fixed world coordinate from r10: independent of source triangle order after retriangulation.
            InnerHullCollision.Bind(ship);Physics.SyncTransforms();
            var part=ship.GetComponentsInChildren<ShipPart>(true).Single(p=>p.sourceId=="n01902");
            var outer=part.GetComponentsInChildren<MeshCollider>().FirstOrDefault(c=>c.name=="Collision piece Hull_CowlExitRing_S")??part.GetComponent<MeshCollider>();var inner=outer.GetComponent<InnerHullCollision>().Inner;
            var go=new GameObject("Known hull contact regression");SceneManager.MoveGameObjectToScene(go,ship.gameObject.scene);
            try{
                var box=go.AddComponent<BoxCollider>();box.size=Vector3.one*.05f;
                var point=new Vector3(3.3790063858f,1.7305132151f,-11.0200004578f);var normal=Vector3.forward;
                bool front=Physics.ComputePenetration(box,point+normal*.015f,Quaternion.identity,outer,outer.transform.position,outer.transform.rotation,out _,out _);
                bool back=Physics.ComputePenetration(box,point-normal*.015f,Quaternion.identity,inner,inner.transform.position,inner.transform.rotation,out _,out _);
                bool isolatedBack=false;var copies=new List<Mesh>();var probes=new List<Surface>();
                try{
                    var ring=ship.Find("ExteriorP2").GetComponentsInChildren<MeshFilter>().Single(m=>m.name=="Hull_CowlExitRing_S");
                    probes=ProbeSurfaces(ship.gameObject,copies,new[]{ring});
                    var reverse=probes[0].collider.gameObject.AddComponent<InnerHullCollision>();reverse.Build(probes[0].collider);Physics.SyncTransforms();
                    isolatedBack=Physics.ComputePenetration(box,point-normal*.015f,Quaternion.identity,reverse.Inner,Vector3.zero,Quaternion.identity,out _,out _);
                }finally{foreach(var p in probes)Object.DestroyImmediate(p.collider.gameObject);foreach(var m in copies)Object.DestroyImmediate(m);}
                Directory.CreateDirectory(Evidence);
                File.WriteAllText(Evidence+"known-contact-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss")+".json",GameJson.Serialize(D.M("version",Version,"point",V(point),"normal",V(normal),"testedCollider",outer.name,"testedMesh",outer.sharedMesh.name,"outerContact",front,"innerContact",back,"isolatedRingInnerContact",isolatedBack,"pass",front&&back,"note","Fixed point diagnostic is independent of the separate sampled Transit verdict; must also pass before installation")));
                return front&&back;
            }finally{Object.DestroyImmediate(go);}
        }
        public string Verify(string expected)
        {
            Guard(expected);Directory.CreateDirectory(Evidence);string dir=Evidence+"native-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");Directory.CreateDirectory(dir);
            var previous=SceneManager.GetActiveScene();bool dirty=previous.isDirty;var cursor=Cursor.lockState;bool visible=Cursor.visible;
            var scene=EditorSceneManager.NewPreviewScene();var materials=new List<Material>();var meshes=new List<Mesh>();
            try{
                var asset=AssetDatabase.LoadAssetAtPath<GameObject>(GameBuild.PrefabPath);var root=((GameObject)PrefabUtility.InstantiatePrefab(asset,scene)).GetComponent<GameRoot>();
                root.Player.GetComponent<CharacterController>().enabled=false;
                root.Mechanism.Bind(root.Ship);root.Mechanism.Player=null;root.Mechanism.SetDocked(true,true);
                var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Folder+"/manifest.json"));var ids=new HashSet<string>(plan.replaced.Concat(plan.kept));
                var dynamicRoots=new[]{"n02137","n02148","n02159","n02170","n02135","n02136","n02146","n02147","n02157","n02158","n02168","n02169"}.Select(root.Mechanism.Resolve).ToArray();
                var original=root.Ship.GetComponentsInChildren<MeshFilter>(true).Where(m=>{var p=m.GetComponent<ShipPart>();var r=m.GetComponent<Renderer>();return p&&ids.Contains(p.sourceId)&&r&&r.enabled&&!dynamicRoots.Any(t=>m.transform==t||m.transform.IsChildOf(t));}).ToArray();
                var baselineSurfaces=ProbeSurfaces(root.gameObject,meshes,original);var baseline=Sweep(root,baselineSurfaces);
                File.WriteAllText(dir+"/gear-baseline.json",GameJson.Serialize(D.M("productionTick",true,"poses",130,"pairs",baseline)));
                foreach(var s in baselineSurfaces)Object.DestroyImmediate(s.collider.gameObject);
                var model=Assemble(root.Ship,materials);
                var surfaces=ProbeSurfaces(model,meshes);var crossings=Sweep(root,surfaces,dir+"/gear-motion.json");
                File.WriteAllText(dir+"/gear-sweep.json",GameJson.Serialize(D.M("productionTick",true,"poses",130,"pairs",crossings,"note","Surface edge crossings; buried structural overlaps require classification, not automatic exemptions")));
                var keptIds=new HashSet<string>(plan.kept);
                var kept=original.Where(m=>keptIds.Contains(m.GetComponent<ShipPart>().sourceId)).ToArray();
                var keptSurfaces=ProbeSurfaces(root.gameObject,meshes,kept);var keptCrossings=Sweep(root,keptSurfaces);
                File.WriteAllText(dir+"/gear-kept.json",GameJson.Serialize(D.M("productionTick",true,"poses",130,"pairs",keptCrossings,"note","Includes retained original static geometry, not only replacement FBX")));
                if(Version=="r12")ExteriorAttachmentVerification.Run(root,dir);
                File.WriteAllText(dir+"/geometry.json",GameJson.Serialize(surfaces.Select(s=>(object)D.M("name",s.name,"vertices",s.vertices.Select(V).ToList(),"triangles",s.triangles)).ToList()));
                bool prefabUnchanged=string.Equals(BackgroundBridge.Hash(LabBuild.Prefab),expected,StringComparison.OrdinalIgnoreCase);
                File.WriteAllText(dir+"/preflight.json",GameJson.Serialize(D.M("prefabUnchanged",prefabUnchanged,"sceneUnchanged",SceneManager.GetActiveScene()==previous&&previous.isDirty==dirty,"cursorUnchanged",Cursor.lockState==cursor&&Cursor.visible==visible,"renderers",surfaces.Count,"triangles",surfaces.Sum(s=>s.triangles.Length/3),"gearCrossingPairs",crossings.Count,"baselineGearCrossingPairs",baseline.Count,"graphicsValidated",false,"installedInGame",false)));
                return dir+"/preflight.json";
            }finally{EditorSceneManager.ClosePreviewScene(scene);foreach(var m in materials)Object.DestroyImmediate(m);foreach(var m in meshes)Object.DestroyImmediate(m);}
        }
    }
}
