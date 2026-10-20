using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Wayfarer.Editor
{
    public static class LabBuild
    {
        internal static string ImportGeneratedOverride,ImportSourceOverride;
        public static string Generated => ImportGeneratedOverride??"Assets/Wayfarer/Generated";
        public const string Prefab = "Assets/Wayfarer/Generated/Kestrel.prefab";
        public const string SceneDir = "Assets/Wayfarer/Scenes";
        public static string Source => ImportSourceOverride??"Library/WayfarerSource";
        [Serializable] class Cutaway { public string[] paths; }
        public static Vector3 V(float[] a) => new Vector3(a[0],a[1],-a[2]);
        public static Vector3 Scale(float[] a) => new Vector3(a[0],a[1],a[2]);
        public static Color C(float[] a) => new Color(a[0],a[1],a[2],a[3]);
        public static Quaternion Q(float[] a) => new Quaternion(-a[0],-a[1],a[2],a[3]);
        public static ShipData ReadSource()
        {
            if (!Directory.Exists(Source)) ZipFile.ExtractToDirectory("SourceData/ship-final.zip",Source);
            return JsonUtility.FromJson<ShipData>(File.ReadAllText(Source+"/ship.json"));
        }
        public static float[] Floats(string path)
        {
            byte[] bytes=File.ReadAllBytes(Source+"/"+path);
            float[] a=new float[bytes.Length/4];Buffer.BlockCopy(bytes,0,a,0,bytes.Length);return a;
        }
        public static Vector3[] Points(string path)
        {
            float[] a=Floats(path);var v=new Vector3[a.Length/3];
            for(int i=0;i<v.Length;i++)v[i]=new Vector3(a[i*3],a[i*3+1],-a[i*3+2]);return v;
        }
        internal static Mesh ConvertMesh(MeshData d)
        {
            var vertices=new List<Vector3>();var normals=new List<Vector3>();var uv=new List<Vector2>();var indices=new List<int[]>();
            foreach(var s in d.surfaces)
            {
                int offset=vertices.Count;var p=Points(s.vertices);vertices.AddRange(p);
                var n=Points(s.normals);normals.AddRange(n.Length==p.Length?n:new Vector3[p.Length]);
                var u=Floats(s.uv);for(int i=0;i<p.Length;i++)uv.Add(u.Length==p.Length*2?new Vector2(u[i*2],1-u[i*2+1]):Vector2.zero);
                byte[] bytes=File.ReadAllBytes(Source+"/"+s.indices);int[] ix=new int[bytes.Length/4];Buffer.BlockCopy(bytes,0,ix,0,bytes.Length);
                for(int i=0;i<ix.Length;i++)ix[i]+=offset;indices.Add(ix);
            }
            var m=new Mesh{name="ShipMesh_"+d.id,indexFormat=vertices.Count>65535?IndexFormat.UInt32:IndexFormat.UInt16};
            m.SetVertices(vertices);m.SetNormals(normals);m.SetUVs(0,uv);m.subMeshCount=indices.Count;
            // Reflect Z to convert handedness. Godot CW indices already become outward Unity triangles.
            for(int i=0;i<indices.Count;i++)m.SetTriangles(indices[i],i);
            m.RecalculateBounds();m.RecalculateTangents();return m;
        }
        static string TexturePath(int id)=>Generated+"/Textures/texture_"+id.ToString("D4")+".png";
        static Texture2D Texture(int id)=>id<0?null:AssetDatabase.LoadAssetAtPath<Texture2D>(TexturePath(id));
        internal static Material ConvertMaterial(MaterialData d)
        {
            bool industrial=d.approximation && (d.family>=0 || d.rough_tex>=0);
            var shader=Shader.Find(industrial?"Wayfarer/Industrial Finish":d.doubleSided&&!d.transparent?"Wayfarer/Double Sided PBR":"Standard");
            if(!shader)throw new Exception("Missing shader for "+d.name);
            var m=new Material(shader){name=d.name};m.color=C(d.color);m.SetFloat("_Metallic",d.metallic);m.SetFloat("_Glossiness",1-d.roughness);
            if(industrial)
            {
                m.SetFloat("_Family",Math.Max(0,d.family));m.SetFloat("_Broad",d.broad_variation>0?d.broad_variation:.06f);
                m.SetFloat("_RoughVariation",d.rough_variation>0?d.rough_variation:.19f);m.SetFloat("_Stain",d.stain_strength);
                m.SetFloat("_Patterned",d.patterned?1:0);m.SetFloat("_Cull",d.doubleSided?0:2);
                if(d.detail_map>=0||d.rough_tex>=0)m.SetTexture("_Detail",Texture(d.detail_map>=0?d.detail_map:d.rough_tex));
                if(d.fabric_map>=0)m.SetTexture("_Fabric",Texture(d.fabric_map));
                if(d.blanket_map>=0)m.SetTexture("_Pattern",Texture(d.blanket_map));
            }
            else
            {
                if(d.albedo>=0)m.mainTexture=Texture(d.albedo);
                if(d.normal>=0){m.SetTexture("_BumpMap",Texture(d.normal));m.EnableKeyword("_NORMALMAP");}
                m.SetColor("_EmissionColor",C(d.emission));if(C(d.emission).maxColorComponent>0){m.globalIlluminationFlags&=~MaterialGlobalIlluminationFlags.EmissiveIsBlack;m.EnableKeyword("_EMISSION");}
                if(d.transparent)
                {
                    m.SetFloat("_Mode",3);m.SetInt("_SrcBlend",(int)BlendMode.One);m.SetInt("_DstBlend",(int)BlendMode.OneMinusSrcAlpha);
                    m.SetInt("_ZWrite",0);m.EnableKeyword("_ALPHAPREMULTIPLY_ON");m.renderQueue=3000;m.SetOverrideTag("RenderType","Transparent");
                }
            }
            return m;
        }
        // Small source convex hulls only. Group coplanar faces before triangulation.
        static int[] Hull(Vector3[] p)
        {
            var faces=new Dictionary<string,List<int>>();var result=new List<int>();var center=p.Aggregate(Vector3.zero,(a,b)=>a+b)/p.Length;
            for(int i=0;i<p.Length;i++)for(int j=i+1;j<p.Length;j++)for(int k=j+1;k<p.Length;k++)
            {
                Vector3 n=Vector3.Cross(p[j]-p[i],p[k]-p[i]);if(n.sqrMagnitude<1e-10f)continue;n.Normalize();
                bool pos=false,neg=false;var on=new List<int>();
                for(int l=0;l<p.Length;l++){float d=Vector3.Dot(n,p[l]-p[i]);if(d>1e-5f)pos=true;else if(d< -1e-5f)neg=true;else on.Add(l);}
                if(pos&&neg)continue;string key=string.Join(",",on);if(faces.ContainsKey(key))continue;faces.Add(key,on);
                Vector3 fc=on.Aggregate(Vector3.zero,(a,b)=>a+p[b])/on.Count;if(Vector3.Dot(n,fc-center)<0)n=-n;
                Vector3 u=(p[on[0]]-fc).normalized,v=Vector3.Cross(n,u);
                on=on.OrderBy(a=>Mathf.Atan2(Vector3.Dot(p[a]-fc,v),Vector3.Dot(p[a]-fc,u))).ToList();
                for(int l=1;l<on.Count-1;l++)result.AddRange(new[]{on[0],on[l],on[l+1]});
            }
            if(result.Count<12)throw new Exception("Invalid convex hull");return result.ToArray();
        }
        internal static void Collider(ColliderData d,GameObject go)
        {
            UnityEngine.Collider collider;
            if(d.type=="BoxShape3D"){var b=go.AddComponent<BoxCollider>();b.size=Scale(d.size);collider=b;}
            else if(d.type=="ConcavePolygonShape3D"||d.type=="ConvexPolygonShape3D")
            {
                var p=Points(d.points);var mesh=new Mesh{name="Collision_"+d.node,indexFormat=IndexFormat.UInt32};mesh.vertices=p;
                mesh.triangles=d.type=="ConvexPolygonShape3D"?Hull(p):Enumerable.Range(0,p.Length).ToArray();mesh.RecalculateBounds();
                AssetDatabase.CreateAsset(mesh,Generated+"/Colliders/Collision_"+d.node+".asset");
                var c=go.AddComponent<MeshCollider>();c.convex=d.type=="ConvexPolygonShape3D";c.sharedMesh=mesh;collider=c;
            }
            else throw new Exception("Unmapped collider "+d.type);
            collider.enabled=!d.disabled;
        }
        [MenuItem("Wayfarer/Build initial lab (once)")]
        public static void Build()
        {
            if(File.Exists(Prefab))throw new Exception("Initial import already exists. Edit the prefab; do not overwrite artists' work.");
            var d=ReadSource();if(d.schema!=1)throw new Exception("Unsupported schema");
            foreach(string folder in new[]{Generated,Generated+"/Meshes",Generated+"/Materials",Generated+"/Textures",Generated+"/Colliders",SceneDir})Directory.CreateDirectory(folder);
            AssetDatabase.Refresh();
            foreach(var t in d.textures)File.Copy(Source+"/"+t.file,TexturePath(t.id),true);
            AssetDatabase.Refresh();
            var normalIds=new HashSet<int>(d.materials.Select(m=>m.normal).Where(i=>i>=0));
            var linearIds=new HashSet<int>(d.materials.SelectMany(m=>new[]{m.detail_map,m.fabric_map,m.rough_tex}).Where(i=>i>=0));
            foreach(var t in d.textures)
            {
                var ti=(TextureImporter)AssetImporter.GetAtPath(TexturePath(t.id));ti.wrapMode=TextureWrapMode.Repeat;ti.mipmapEnabled=true;
                ti.sRGBTexture=!linearIds.Contains(t.id);if(normalIds.Contains(t.id))ti.textureType=TextureImporterType.NormalMap;ti.SaveAndReimport();
            }
            var meshes=new Mesh[d.meshes.Length];var materials=new Material[d.materials.Length];
            try
            {
                AssetDatabase.StartAssetEditing();
                foreach(var m in d.meshes){meshes[m.id]=ConvertMesh(m);AssetDatabase.CreateAsset(meshes[m.id],Generated+"/Meshes/Mesh_"+m.id.ToString("D4")+".asset");}
                foreach(var m in d.materials){materials[m.id]=ConvertMaterial(m);AssetDatabase.CreateAsset(materials[m.id],Generated+"/Materials/"+m.id.ToString("D3")+"_"+m.name+".mat");}
            }
            finally{AssetDatabase.StopAssetEditing();}
            var nodes=new GameObject[d.nodes.Length];var visible=new bool[nodes.Length];
            var font=AssetDatabase.LoadAssetAtPath<Font>("Assets/Wayfarer/Fonts/NotoSansSC.ttf");
            foreach(var n in d.nodes)
            {
                var go=new GameObject(n.name);nodes[n.id]=go;if(n.parent>=0)go.transform.SetParent(nodes[n.parent].transform,false);
                go.transform.localPosition=V(n.position);go.transform.localRotation=Q(n.rotation);go.transform.localScale=Scale(n.scale);
                visible[n.id]=n.visible&&(n.parent<0||visible[n.parent]);var part=go.AddComponent<ShipPart>();
                part.sourceId=n.bindingId;part.sourcePath=n.sourcePath;part.exterior=n.exterior;part.sourceVisible=visible[n.id];
                if(n.mesh>=0)
                {
                    go.AddComponent<MeshFilter>().sharedMesh=meshes[n.mesh];var r=go.AddComponent<MeshRenderer>();r.enabled=visible[n.id];
                    r.sharedMaterials=n.materials.Select(id=>id<0?materials[0]:materials[id]).ToArray();
                }
                if(!string.IsNullOrEmpty(n.label))
                {
                    var label=new GameObject("Static label");label.transform.SetParent(go.transform,false);
                    // Godot Label3D faces local +Z; after handedness reflection it faces -Z, like TextMesh.
                    var t=label.AddComponent<TextMesh>();t.text=n.label;t.font=font;t.fontSize=64;t.characterSize=n.textSize/64f*10f;
                    t.anchor=TextAnchor.MiddleCenter;t.alignment=TextAlignment.Center;t.color=C(n.textColor);
                    var r=label.GetComponent<MeshRenderer>();r.sharedMaterial=font.material;r.enabled=visible[n.id];
                }
                if(!string.IsNullOrEmpty(n.lightType))
                {
                    var light=go.AddComponent<Light>();light.type=n.lightType=="spot"?LightType.Spot:LightType.Point;
                    light.color=C(n.lightColor);light.intensity=n.energy;light.range=n.range;light.spotAngle=Mathf.Clamp(n.angle,1,179);light.enabled=visible[n.id];light.shadows=LightShadows.None;
                }
            }
            foreach(var c in d.colliders)Collider(c,nodes[c.node]);
            var root=nodes[0];PrefabUtility.SaveAsPrefabAsset(root,Prefab);Object.DestroyImmediate(root);AssetDatabase.SaveAssets();
            CreateScene("ExteriorLab",false);CreateScene("InteriorLab",true);
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(SceneDir+"/ExteriorLab.unity",true),new EditorBuildSettingsScene(SceneDir+"/InteriorLab.unity",true)};
            PlayerSettings.companyName="Wayfarer Lab";PlayerSettings.productName="逐光：飞船美术试验";
            PlayerSettings.colorSpace=ColorSpace.Linear;EditorSettings.serializationMode=SerializationMode.ForceText;
            AssetDatabase.SaveAssets();LabVerify.Run();
        }
        static void CreateScene(string name,bool cutaway)
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var root=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Prefab));
            if(cutaway)
            {
                var paths=new HashSet<string>(JsonUtility.FromJson<Cutaway>(File.ReadAllText(Source+"/cutaway.json")).paths);
                foreach(var p in root.GetComponentsInChildren<ShipPart>(true))if(paths.Contains(p.sourcePath))
                    foreach(var r in p.GetComponentsInChildren<Renderer>(true)){r.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
            }
            RenderSettings.ambientMode=AmbientMode.Trilight;RenderSettings.ambientSkyColor=new Color(.32f,.39f,.46f);RenderSettings.ambientEquatorColor=new Color(.16f,.19f,.23f);RenderSettings.ambientGroundColor=new Color(.08f,.09f,.1f);
            RenderSettings.skybox=null;RenderSettings.fog=false;
            var key=new GameObject("Studio key").AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.25f;key.color=new Color(1,.94f,.85f);key.transform.rotation=Quaternion.Euler(40,-35,0);key.shadows=LightShadows.Soft;
            var fill=new GameObject("Studio fill").AddComponent<Light>();fill.type=LightType.Directional;fill.intensity=.4f;fill.color=new Color(.6f,.75f,1);fill.transform.rotation=Quaternion.Euler(20,145,0);
            var camera=new GameObject("Inspection Camera").AddComponent<Camera>();camera.tag="MainCamera";camera.nearClipPlane=.03f;camera.farClipPlane=500;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.025f,.035f,.05f);
            camera.transform.position=cutaway?new Vector3(17,15,18):new Vector3(29,18,34);camera.transform.LookAt(new Vector3(0,1,1));camera.fieldOfView=48;
            EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(),SceneDir+"/"+name+".unity");
        }
    }
}
