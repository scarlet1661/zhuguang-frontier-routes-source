using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Executed ONLY in Intermediate/UnityReadOnlyExport. Never save or build production assets.
public static class UnityReadOnlyExport
{
    [Serializable] public class MeshInfo { public string id,name; public Vector3[] vertices,normals; public Vector2[] uv; public Sub[] submeshes; }
    [Serializable] public class Sub { public int[] triangles; }
    [Serializable] public class MatInfo { public string id,name,shader; public Color color,emission; public float metallic,roughness,family,broad,stain,roughVariation,patterned; public bool twoSided,transparent; public Tex[] textures; }
    [Serializable] public class Tex {public string property,file; public Vector2 scale,offset;}
    [Serializable] public class Part { public string id,name,path,parent,sourceId,group; public float[] matrix; public bool active,visible,shadow; public string mesh; public string[] materials; }
    [Serializable] public class Lamp { public string id,type; public Color color; public float intensity,range,spotAngle,innerSpotAngle; public bool shadows; }
    [Serializable] public class Label { public string id,text,font; public int anchor,alignment,fontSize; public float characterSize,lineSpacing; public Color color; public Vector3 boundsCenter,boundsSize; }
    [Serializable] public class Contact {public string id,node,type,mesh;public Vector3 center,size;public float radius,height;public int direction;public bool trigger;}
    [Serializable] public class SourceAsset {public string path,sha256;}
    [Serializable] public class Snapshot {public string version="MAIN-124",sourcePrefabHash;public SourceAsset[] sourceAssets;public Part[] parts;public MatInfo[] materials;public Lamp[] lights;public Label[] labels;public Contact[] colliders; public int triangles,meshCount;}
    static string Output;
    static string Prefix="";
    static Dictionary<Mesh,string> meshes=new Dictionary<Mesh,string>();
    static Dictionary<Material,string> mats=new Dictionary<Material,string>();
    static List<MatInfo> matData=new List<MatInfo>();
    static Dictionary<Texture,string> textures=new Dictionary<Texture,string>();
    static int triangles;
    static string Hash(string path){using(var h=System.Security.Cryptography.SHA256.Create())return BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();}
    static float F(Material m,string k,float value){return m.HasProperty(k)?m.GetFloat(k):value;}
    static Color C(Material m,string k,Color value){return m.HasProperty(k)?m.GetColor(k):value;}
    static string MeshId(Mesh m)
    {
        if(meshes.TryGetValue(m,out string id))return id;
        id="mesh_"+meshes.Count.ToString("D4");meshes.Add(m,id);
        var subs=Enumerable.Range(0,m.subMeshCount).Select(i=>new Sub{triangles=m.GetTriangles(i)}).ToArray();
        triangles+=subs.Sum(s=>s.triangles.Length/3);
        File.WriteAllText(Output+"/Meshes/"+id+".json",JsonUtility.ToJson(new MeshInfo{id=id,name=m.name,vertices=m.vertices,normals=m.normals,uv=m.uv,submeshes=subs}));
        return id;
    }
    static string MatId(Material m)
    {
        if(!m)throw new Exception("Missing material");
        if(mats.TryGetValue(m,out string id))return id;
        id=Prefix+"mat_"+mats.Count.ToString("D4");mats.Add(m,id);
        var tex=new List<Tex>();
        foreach(string property in m.GetTexturePropertyNames()){
            Texture t=m.GetTexture(property);if(!t)continue;
            string path=AssetDatabase.GetAssetPath(t);if(!File.Exists(path))continue;
            if(!textures.TryGetValue(t,out string file)){
                file="Textures/tex_"+textures.Count.ToString("D3")+Path.GetExtension(path).ToLowerInvariant();
                File.Copy(path,Output+"/"+file,false);textures.Add(t,file);
            }
            tex.Add(new Tex{property=property,file=file,scale=m.GetTextureScale(property),offset=m.GetTextureOffset(property)});
        }
        matData.Add(new MatInfo{id=id,name=m.name,shader=m.shader.name,
            color=C(m,"_Color",C(m,"_BaseColor",Color.gray)),emission=C(m,"_EmissionColor",Color.black),
            metallic=F(m,"_Metallic",0),roughness=m.HasProperty("_Roughness")?m.GetFloat("_Roughness"):1-F(m,"_Glossiness",F(m,"_Smoothness",.4f)),
            family=F(m,"_Family",0),broad=F(m,"_Broad",0),stain=F(m,"_Stain",0),roughVariation=F(m,"_RoughVariation",0),patterned=F(m,"_Patterned",0),
            twoSided=F(m,"_Cull",2)==0||m.shader.name.Contains("Glass")||m.shader.name.Contains("Double"),
            transparent=m.renderQueue>=3000||m.shader.name.Contains("Glass"),textures=tex.ToArray()});
        return id;
    }
    static float[] Matrix(Matrix4x4 m){var a=new float[16];for(int r=0;r<4;r++)for(int c=0;c<4;c++)a[r*4+c]=m[r,c];return a;}
    static string PathOf(Transform t,Transform root){if(t==root)return root.name;return PathOf(t.parent,root)+"/"+t.name;}
    public static void Run(){Export(false,false);}
    public static void RunWorld(){Export(true,false);}
    public static void RunCargo(){Export(false,true);}
    public static void RunCabin(){Export(false,false,true);}
    [Serializable] public class LayerRow {public string id,path;public int layer;}
    [Serializable] public class LayerRows {public LayerRow[] rows;}
    public static void WorldLayers()
    {
        string cwd=Path.GetFullPath(Directory.GetCurrentDirectory()).Replace('\\','/');
        if(!cwd.EndsWith("/Starship-Unreal-Lab/Intermediate/UnityReadOnlyExport",StringComparison.Ordinal))throw new Exception("Isolated export only");
        string path=Path.GetFullPath("../../SourceData/RuntimeWorld");
        if(File.Exists(path+"/layers.json"))throw new Exception("World layers already recorded");
        var snapshot=JsonUtility.FromJson<Snapshot>(File.ReadAllText(path+"/ship.json"));var rows=new List<LayerRow>();
        foreach(var asset in snapshot.sourceAssets){
            if(Hash(asset.path)!=asset.sha256||Hash(Path.GetFullPath("../../../Starship-Unity-Lab/"+asset.path))!=asset.sha256)throw new Exception("World source changed");
            var root=PrefabUtility.LoadPrefabContents(asset.path);
            try{foreach(var t in root.GetComponentsInChildren<Transform>(true)){
                var p=snapshot.parts[rows.Count];if(p.path!=PathOf(t,root.transform))throw new Exception("Transform order changed");
                rows.Add(new LayerRow{id=p.id,path=p.path,layer=t.gameObject.layer});
            }}finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        if(rows.Count!=snapshot.parts.Length)throw new Exception("Incomplete world layer mapping");
        File.WriteAllText(path+"/layers.json",JsonUtility.ToJson(new LayerRows{rows=rows.ToArray()},true));
        Debug.Log("WAYFARER_WORLD_LAYERS_OK "+rows.Count);
    }
    static void Export(bool world,bool cargo,bool cabin=false)
    {
        string cwd=Path.GetFullPath(Directory.GetCurrentDirectory()).Replace('\\','/');
        if(!cwd.EndsWith("/Starship-Unreal-Lab/Intermediate/UnityReadOnlyExport",StringComparison.Ordinal))throw new Exception("Isolated export project required");
        Output=Path.GetFullPath(cabin?"../../SourceData/RuntimeCabin":cargo?"../../SourceData/RuntimeCargo":world?"../../SourceData/RuntimeWorld":"../../SourceData").Replace('\\','/');
        if(File.Exists(Output+"/ship.json")||(world||cargo||cabin)&&Directory.Exists(Output))throw new Exception("Existing snapshot must not be replaced");
        Prefix=cabin?"k":cargo?"c":world?"w":"";
        var assets=cargo?new[]{"Assets/Wayfarer/World/PayloadPrototypes.prefab","Assets/Wayfarer/World/CasePrototypes.prefab","Assets/Wayfarer/World/CargoRover.prefab"}:world?new[]{"Assets/Wayfarer/World/OrbitalWorld.prefab","Assets/Wayfarer/World/SpacePresentation.prefab"}:new[]{"Assets/Wayfarer/Generated/Kestrel.prefab","Assets/Wayfarer/World/MissionFixtures.prefab"};
        if(world||cargo||cabin)foreach(string asset in assets){string actual=Path.GetFullPath("../../../Starship-Unity-Lab/"+asset);if(Hash(actual)!=Hash(asset))throw new Exception("Isolated prefab is stale: "+asset);}
        Directory.CreateDirectory(Output+"/Meshes");Directory.CreateDirectory(Output+"/Textures");
        var parts=new List<Part>();var lamps=new List<Lamp>();var labels=new List<Label>();var contacts=new List<Contact>();
        foreach(string asset in assets){
            var root=PrefabUtility.LoadPrefabContents(asset);
            try{
                // Source prototypes are intentionally hidden until cloned by
                // CargoPresentation. Reveal only this unloaded export copy.
                if(cargo){foreach(var t in root.GetComponentsInChildren<Transform>(true))t.gameObject.SetActive(true);foreach(var r in root.GetComponentsInChildren<Renderer>(true))r.enabled=true;foreach(var c in root.GetComponentsInChildren<Collider>(true))c.enabled=true;}
                var selected=new HashSet<Transform>();if(cabin){
                    var upgrades=new HashSet<string>(new[]{"n01956","n02044","n02006","n02094","n02024","n02112"});
                    foreach(var t in root.GetComponentsInChildren<Transform>(true)){var id=t.GetComponent<Wayfarer.ShipPart>();bool wanted=id&&upgrades.Contains(id.sourceId)||PathOf(t,root.transform)=="MissionFixtures/CargoBerths/Berth2"||PathOf(t,root.transform)=="MissionFixtures/CargoBerths/Berth4";if(!wanted)continue;foreach(var child in t.GetComponentsInChildren<Transform>(true)){selected.Add(child);child.gameObject.SetActive(true);}foreach(var r in t.GetComponentsInChildren<Renderer>(true))r.enabled=true;foreach(var c in t.GetComponentsInChildren<Collider>(true))c.enabled=true;}
                }
                var transforms=root.GetComponentsInChildren<Transform>(true);var ids=transforms.ToDictionary(t=>t,t=>Prefix+"part_"+(parts.Count+Array.IndexOf(transforms,t)).ToString("D5"));
                foreach(var t in transforms){
                    var part=t.GetComponent<Wayfarer.ShipPart>();var mr=t.GetComponent<MeshRenderer>();var mf=t.GetComponent<MeshFilter>();
                    var tm=t.GetComponent<TextMesh>();
                    var p=new Part{id=ids[t],name=t.name,path=PathOf(t,root.transform),parent=t==root.transform?"":ids[t.parent],sourceId=part?part.sourceId:"",
                        matrix=Matrix(root.transform.worldToLocalMatrix*t.localToWorldMatrix),active=t.gameObject.activeInHierarchy,
                        visible=(!cabin||selected.Contains(t))&&t.gameObject.activeInHierarchy&&mr&&mr.enabled,shadow=mr&&mr.shadowCastingMode!=ShadowCastingMode.Off,
                        group=cargo?(asset.Contains("CargoRover")?"Rover":asset.Contains("CasePrototypes")?"Case":"Pallet"):world?(asset.Contains("SpacePresentation")?"Space":"World"):(asset.Contains("MissionFixtures")?"Fixtures":(part&&part.exterior?"Exterior":"Ship"))};
                    if(mf&&mf.sharedMesh){p.mesh=MeshId(mf.sharedMesh);p.materials=mr?mr.sharedMaterials.Select(MatId).ToArray():new string[0];}
                    parts.Add(p);
                    if(cabin&&!selected.Contains(t))continue;
                    var l=t.GetComponent<Light>();if(l&&l.enabled&&p.active)lamps.Add(new Lamp{id=p.id,type=l.type.ToString(),color=l.color,intensity=l.intensity,range=l.range,spotAngle=l.spotAngle,innerSpotAngle=l.innerSpotAngle,shadows=l.shadows!=LightShadows.None});
                    if(tm&&p.visible){
                        if(tm.font)tm.font.RequestCharactersInTexture(tm.text,tm.fontSize,tm.fontStyle);
                        labels.Add(new Label{id=p.id,text=tm.text,font=tm.font?AssetDatabase.GetAssetPath(tm.font):"",anchor=(int)tm.anchor,alignment=(int)tm.alignment,fontSize=tm.fontSize,characterSize=tm.characterSize,lineSpacing=tm.lineSpacing,color=tm.color,boundsCenter=mr.localBounds.center,boundsSize=mr.localBounds.size});
                    }
                    foreach(var c in t.GetComponents<Collider>()){
                        if(!c.enabled||!p.active)continue;
                        var q=new Contact{id=Prefix+"contact_"+contacts.Count.ToString("D4"),node=p.id,type=c.GetType().Name,trigger=c.isTrigger};
                        if(c is MeshCollider mc&&mc.sharedMesh)q.mesh=MeshId(mc.sharedMesh);
                        else if(c is BoxCollider bc){q.center=bc.center;q.size=bc.size;}
                        else if(c is SphereCollider sc){q.center=sc.center;q.radius=sc.radius;}
                        else if(c is CapsuleCollider cc){q.center=cc.center;q.radius=cc.radius;q.height=cc.height;q.direction=cc.direction;}
                        else throw new Exception("Unsupported collider "+q.type);
                        contacts.Add(q);
                    }
                }
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        var used=new HashSet<string>(parts.Where(p=>p.visible&&p.materials!=null).SelectMany(p=>p.materials));
        var data=new Snapshot{version=cabin?"MAIN-131-Cabin":cargo?"MAIN-131-Cargo":world?"MAIN-131-World":"MAIN-124",sourcePrefabHash=Hash(assets[0]),sourceAssets=assets.Select(a=>new SourceAsset{path=a,sha256=Hash(a)}).ToArray(),parts=parts.ToArray(),materials=cabin?matData.Where(m=>used.Contains(m.id)).ToArray():matData.ToArray(),lights=lamps.ToArray(),labels=labels.ToArray(),colliders=contacts.ToArray(),meshCount=meshes.Count,triangles=triangles};
        File.WriteAllText(Output+"/ship.json",JsonUtility.ToJson(data,true));
        File.Copy("Assets/Wayfarer/Fonts/NotoSansSC.ttf",Output+"/NotoSansSC.ttf",false);
        Debug.Log("WAYFARER_EXPORT_OK parts="+parts.Count+" visible="+parts.Count(p=>p.visible)+" meshes="+meshes.Count+" materials="+mats.Count+" labels="+labels.Count+" lights="+lamps.Count+" colliders="+contacts.Count);
    }
}
