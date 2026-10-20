using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;

namespace Wayfarer.Editor
{
    public static class LabVerify
    {
        [Serializable] class Report
        {
            public string utc,error,productionPrefabHash,graphicsDevice;
            public bool passed,gpuVerified=false,gameplayMigrated=false;
            public int nodes,meshes,materials,colliders,renderers;
            public List<string> checks=new List<string>();
        }
        static Report report;
        static void Check(bool yes,string name){if(!yes)throw new Exception("FAIL: "+name);report.checks.Add(name);}
        [MenuItem("Wayfarer/Verify lab (headless evidence)")]
        public static void Run()
        {
            report=new Report{utc=DateTime.UtcNow.ToString("o"),graphicsDevice=SystemInfo.graphicsDeviceType.ToString()};
            string outDir="Automation/Verification/"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff");Directory.CreateDirectory(outDir);
            try
            {
                VerifyShip();VerifyBridge();report.passed=true;
            }
            catch(Exception e){report.error=e.ToString();throw;}
            finally
            {
                BackgroundBridge.TestQueue=null;
                File.WriteAllText(outDir+"/report.json",JsonUtility.ToJson(report,true));
                Debug.Log("WAYFARER_LAB_VERIFY "+JsonUtility.ToJson(report));
            }
        }
        static void VerifyShip()
        {
            ShipData d=LabBuild.ReadSource();report.productionPrefabHash=BackgroundBridge.Hash(LabBuild.Prefab);
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try
            {
                var parts=root.GetComponentsInChildren<ShipPart>(true);report.nodes=parts.Length;
                Check(parts.Length==d.nodes.Length,"all source spatial nodes retained");var byId=parts.ToDictionary(p=>p.sourceId);
                foreach(var n in d.nodes)
                {
                    var p=byId[n.bindingId];var t=p.transform;
                    if((t.localPosition-LabBuild.V(n.position)).sqrMagnitude>1e-8||(t.localScale-LabBuild.Scale(n.scale)).sqrMagnitude>1e-8||Quaternion.Angle(t.localRotation,LabBuild.Q(n.rotation))>.05f)throw new Exception("Transform mismatch "+n.sourcePath);
                    if(n.parent>=0&&t.parent.GetComponent<ShipPart>().sourceId!=d.nodes[n.parent].bindingId)throw new Exception("Parent mismatch");
                    if(n.mesh>=0&&p.GetComponent<MeshFilter>().sharedMesh==null)throw new Exception("Missing mesh "+n.name);
                }
                Check(true,"every local transform and parent preserved after handedness conversion");
                foreach(var m in d.meshes)
                {
                    var unity=AssetDatabase.LoadAssetAtPath<Mesh>(LabBuild.Generated+"/Meshes/Mesh_"+m.id.ToString("D4")+".asset");
                    var expected=m.surfaces.SelectMany(s=>LabBuild.Points(s.vertices)).ToArray();var actual=unity.vertices;
                    if(actual.Length!=expected.Length||actual.Where((v,i)=>(v-expected[i]).sqrMagnitude>1e-10f).Any())throw new Exception("Mesh vertex mismatch "+m.id);
                    if(unity.subMeshCount!=m.surfaces.Length)throw new Exception("Submesh mismatch");
                    for(int j=0;j<m.surfaces.Length;j++)if(unity.GetIndexCount(j)!=(uint)m.surfaces[j].indexCount)throw new Exception("Index mismatch");
                }
                report.meshes=d.meshes.Length;Check(true,"all mesh vertices and submesh index counts match source");
                var colliders=root.GetComponentsInChildren<Collider>(true);report.colliders=colliders.Length;
                Check(colliders.Length==d.colliders.Length,"all collision shapes retained");
                foreach(var c in d.colliders)
                {
                    var go=byId[d.nodes[c.node].bindingId];var actual=go.GetComponent<Collider>();
                    if(actual.enabled==c.disabled)throw new Exception("Collider enable mismatch");
                    if(actual is BoxCollider box&&(box.size-LabBuild.Scale(c.size)).sqrMagnitude>1e-10f)throw new Exception("Box shape mismatch");
                    if(actual is MeshCollider mesh)
                    {
                        if(!mesh.sharedMesh||mesh.sharedMesh.triangles.Length<3)throw new Exception("Missing collision mesh");
                        if(mesh.convex!=(c.type=="ConvexPolygonShape3D"))throw new Exception("Convex flag mismatch");
                        var points=LabBuild.Points(c.points);Bounds b=new Bounds(points[0],Vector3.zero);foreach(var p in points)b.Encapsulate(p);
                        if((b.size-mesh.sharedMesh.bounds.size).sqrMagnitude>1e-8f)throw new Exception("Collision bounds mismatch");
                    }
                }
                Check(true,"collision dimensions, bounds, convex flags and disabled states preserved");
                var materials=AssetDatabase.FindAssets("t:Material",new[]{LabBuild.Generated+"/Materials"});report.materials=materials.Length;
                Check(materials.Length==d.materials.Length,"every source material has an editable Unity asset");
                foreach(var m in d.materials)
                {
                    var converted=AssetDatabase.LoadAssetAtPath<Material>(LabBuild.Generated+"/Materials/"+m.id.ToString("D3")+"_"+m.name+".mat");
                    if(converted==null||converted.shader==null||converted.shader.name.Contains("InternalError"))throw new Exception("Missing material shader");
                    if((Vector4)(converted.color-LabBuild.C(m.color))!=Vector4.zero)throw new Exception("Tint mismatch");
                }
                Check(true,"material tint and shader references survive serialization");report.renderers=root.GetComponentsInChildren<Renderer>(true).Length;
            }
            finally{PrefabUtility.UnloadPrefabContents(root);}
            foreach(var shader in new[]{"Wayfarer/Industrial Finish","Wayfarer/Double Sided PBR"})
            {
                var messages=ShaderUtil.GetShaderMessages(Shader.Find(shader));
                Check(!messages.Any(m=>m.severity.ToString()=="Error"),"shader import has no reported errors: "+shader);
            }
            int exteriorEnabled=0,interiorEnabled=0;
            foreach(string name in new[]{"ExteriorLab","InteriorLab"})
            {
                var scene=EditorSceneManager.OpenScene(LabBuild.SceneDir+"/"+name+".unity",OpenSceneMode.Single);
                var ship=scene.GetRootGameObjects().Single(g=>g.name=="Kestrel");
                Check(PrefabUtility.IsPartOfPrefabInstance(ship),name+" uses editable original prefab instance");
                Check(ship.GetComponentsInChildren<ShipPart>(true).Length==d.nodes.Length,name+" retains all source nodes");
                int count=ship.GetComponentsInChildren<Renderer>(true).Count(r=>r.enabled);if(name=="ExteriorLab")exteriorEnabled=count;else interiorEnabled=count;
                Check(scene.GetRootGameObjects().Any(g=>g.GetComponent<Camera>()),name+" has inspection camera");
                if(name=="ExteriorLab")
                {
                    Physics.SyncTransforms();int hits=0;
                    foreach(var collider in ship.GetComponentsInChildren<MeshCollider>(true).Where(c=>c.enabled))
                    {
                        var vertices=collider.sharedMesh.vertices;var indices=collider.sharedMesh.triangles;bool hit=false;
                        for(int j=0;j<indices.Length&&!hit;j+=3)
                        {
                            Vector3 a=collider.transform.TransformPoint(vertices[indices[j]]),b=collider.transform.TransformPoint(vertices[indices[j+1]]),c=collider.transform.TransformPoint(vertices[indices[j+2]]);
                            Vector3 normal=Vector3.Cross(b-a,c-a);if(normal.sqrMagnitude<1e-10f)continue;normal.Normalize();Vector3 center=(a+b+c)/3;
                            hit=collider.Raycast(new Ray(center+normal*.1f,-normal),out var _,.2f)||collider.Raycast(new Ray(center-normal*.1f,normal),out var _,.2f);
                        }
                        if(!hit)throw new Exception("Unity physics failed collision surface raycast "+collider.name);hits++;
                    }
                    Check(hits==d.colliders.Count(c=>c.type!="BoxShape3D"&&!c.disabled),"Unity physics cooks and ray-hits every enabled imported mesh collider");
                }
            }
            Check(interiorEnabled>500&&interiorEnabled<exteriorEnabled,"interior cutaway removes occluders without deleting geometry");
            Check(BackgroundBridge.Hash(LabBuild.Prefab)==report.productionPrefabHash,"opening cutaway does not modify original prefab");
        }
        static LabResult Send(LabRequest request)
        {
            File.WriteAllText(BackgroundBridge.Queue+"/Inbox/"+request.id+".json",JsonUtility.ToJson(request,true));
            Check(BackgroundBridge.PumpOne(),"queue processed "+request.id);
            return JsonUtility.FromJson<LabResult>(File.ReadAllText(BackgroundBridge.Queue+"/Results/"+request.id+".json"));
        }
        static void VerifyBridge()
        {
            string fixture=LabBuild.Generated+"/TestFixtures/"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(fixture);AssetDatabase.Refresh();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var go=GameObject.CreatePrimitive(PrimitiveType.Cube);go.name="Synthetic fixture";go.AddComponent<ShipPart>().sourceId="test";
            string prefab=fixture+"/Fixture.prefab",matPath=fixture+"/Fixture.mat";
            var mat=new Material(Shader.Find("Standard"));AssetDatabase.CreateAsset(mat,matPath);go.GetComponent<Renderer>().sharedMaterial=mat;
            PrefabUtility.SaveAsPrefabAsset(go,prefab);Object.DestroyImmediate(go);
            EditorSceneManager.SaveScene(SceneManager.GetActiveScene(),fixture+"/Empty.unity");AssetDatabase.SaveAssets();
            BackgroundBridge.TestQueue="Automation/BridgeTests/"+Guid.NewGuid().ToString("N");BackgroundBridge.EnsureDirectories();
            Check(BackgroundBridge.BusyReason()==null,"clean editor allows queue operations");
            Check(Send(new LabRequest{id="status",operation="status"}).status=="ok","status request returns receipt");
            var before=BackgroundBridge.Hash(prefab);var list=Send(new LabRequest{id="list",operation="list_parts",assetPath=prefab});
            Check(list.parts.Length==1&&list.parts[0].id=="test"&&list.beforeHash==before,"part listing exposes identity and optimistic hash");
            var request=new LabRequest{id="move",operation="set_transform",assetPath=prefab,targetId="test",expectedHash=before,position=new[]{1.25f,2f,-3f},rotation=new[]{0f,0f,0f,1f},scale=new[]{1f,2f,1f}};
            var moved=Send(request);Check(moved.status=="ok"&&moved.beforeHash!=moved.afterHash,"background transform saved");
            var loaded=PrefabUtility.LoadPrefabContents(prefab);Check(loaded.transform.localPosition==new Vector3(1.25f,2,-3)&&loaded.transform.localScale==new Vector3(1,2,1),"saved transform survives fresh prefab reload");PrefabUtility.UnloadPrefabContents(loaded);
            Check(BackgroundBridge.Hash(moved.backup)==before,"pre-edit backup retains exact bytes");
            var duplicate=Send(request);Check(duplicate.afterHash==moved.afterHash&&BackgroundBridge.Hash(prefab)==moved.afterHash,"same request ID does not apply twice");
            request.id="stale";var stale=Send(request);Check(stale.status=="error"&&stale.message.Contains("Stale"),"stale version rejected");
            request.id="move";request.position=new[]{9f,9f,9f};Send(request);
            Check(File.Exists(BackgroundBridge.Queue+"/Results/move-duplicate-conflict.json")&&BackgroundBridge.Hash(prefab)==moved.afterHash,"ID reuse with changed payload is rejected without asset changes");
            request.id="badscale";request.expectedHash=moved.afterHash;request.scale=new[]{0f,1f,1f};
            Check(Send(request).status=="error"&&BackgroundBridge.Hash(prefab)==moved.afterHash,"invalid transform rejected before mutation");
            var bad=Send(new LabRequest{id="escape",operation="list_parts",assetPath="Assets/Wayfarer/Generated/../Other.prefab"});Check(bad.status=="error","path traversal rejected");
            var unsupported=Send(new LabRequest{id="code",operation="execute_code"});Check(unsupported.status=="error","arbitrary code command rejected");
            var material=Send(new LabRequest{id="paint",operation="set_material",assetPath=matPath,expectedHash=BackgroundBridge.Hash(matPath),color=new[]{.2f,.3f,.4f,1f},metallic=.6f,roughness=.7f});
            Check(material.status=="ok","material patch persisted");AssetDatabase.ImportAsset(matPath,ImportAssetOptions.ForceUpdate);mat=AssetDatabase.LoadAssetAtPath<Material>(matPath);
            Check(Mathf.Abs(mat.GetFloat("_Metallic")-.6f)<.00001f&&Mathf.Abs(mat.GetFloat("_Glossiness")-.3f)<.00001f&&Mathf.Abs(mat.color.g-.3f)<.00001f,"material values survive asset reimport");
            var dirty=new GameObject("unsaved user edit");EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
            var wait=new LabRequest{id="dirty",operation="list_parts",assetPath=prefab};File.WriteAllText(BackgroundBridge.Queue+"/Inbox/dirty.json",JsonUtility.ToJson(wait));
            Check(!BackgroundBridge.PumpOne()&&File.Exists(BackgroundBridge.Queue+"/Inbox/dirty.json"),"dirty scene leaves request queued");
            Object.DestroyImmediate(dirty);EditorSceneManager.SaveScene(SceneManager.GetActiveScene());Check(BackgroundBridge.PumpOne(),"queue resumes after user work saved");
            Check(BackgroundBridge.Hash(LabBuild.Prefab)==report.productionPrefabHash,"bridge tests never changed original ship prefab");
            File.WriteAllText(BackgroundBridge.Queue+"/Processing/interrupted.json",JsonUtility.ToJson(new LabRequest{id="interrupted",operation="set_transform"}));
            BackgroundBridge.PumpOne();
            Check(JsonUtility.FromJson<LabResult>(File.ReadAllText(BackgroundBridge.Queue+"/Results/interrupted.json")).status=="interrupted","interrupted requests are reported, never automatically replayed");
            BackgroundBridge.TestQueue=null;
            EditorSceneManager.OpenScene(LabBuild.SceneDir+"/ExteriorLab.unity",OpenSceneMode.Single);
            AssetDatabase.DeleteAsset(fixture);
        }
        public static void FinalizeDelivery()
        {
            if(!Application.isBatchMode)throw new Exception("Headless delivery entry only");
            // Remove only our synthetic verification assets; receipts and backups remain outside Assets.
            string fixtures=LabBuild.Generated+"/TestFixtures";
            if(Directory.Exists(fixtures))
            {
                foreach(string path in Directory.GetDirectories(fixtures))
                    if(!Guid.TryParseExact(Path.GetFileName(path),"N",out var _))throw new Exception("Unexpected fixture folder; refusing cleanup");
                if(!AssetDatabase.DeleteAsset(fixtures))throw new Exception("Fixture cleanup failed");
            }
            EditorSceneManager.OpenScene(LabBuild.SceneDir+"/ExteriorLab.unity",OpenSceneMode.Single);
            BackgroundBridge.ProcessPendingOnce();
            AssetDatabase.SaveAssets();
        }
    }
}
