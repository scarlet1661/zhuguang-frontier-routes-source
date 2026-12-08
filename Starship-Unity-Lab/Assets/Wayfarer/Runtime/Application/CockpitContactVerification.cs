using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Wayfarer.Game;
using Object=UnityEngine.Object;

namespace Wayfarer.ApplicationModel
{
    // MAIN-122: side cabinets already have independent contact, but the adjacent
    // wall returns did not. Exercise the shipping controller and the exact art
    // surfaces without input or personal saves.
    public static class CockpitContactVerification
    {
        public const string ContactRoot="CockpitWallContacts";
        public static readonly string[] Surfaces={
            "Cockpit_n00103_body","Cockpit_n00103_top","Cockpit_n00106_panel","Cockpit_n00108_panel","CockpitWallReturnLeft",
            "Cockpit_n00114_body","Cockpit_n00114_top","Cockpit_n00117_panel","Cockpit_n00119_panel","CockpitWallReturnRight"};
        public static readonly string[] ContactSurfaces={"CockpitWallReturnLeft","CockpitWallReturnRight"};
        static object V(Vector3 v)=>D.A(v.x,v.y,v.z);
        public static bool Run(GameRoot root,string directory,bool requireContacts=true)
        {
            var checks=new List<object>();var walks=new List<object>();
            void Check(string name,bool pass)=>checks.Add(D.M("name",name,"pass",pass));
            var scene=root.gameObject.scene;var mechanism=root.Mechanism;var oldPlayer=mechanism.Player;
            var oldBody=root.Player.GetComponent<CharacterController>();bool bodyEnabled=oldBody.enabled;oldBody.enabled=false;
            var source=root.Ship.GetComponentsInChildren<MeshFilter>(true).Where(m=>Surfaces.Contains(m.name)&&m.GetComponent<Renderer>()&&m.GetComponent<Renderer>().enabled).ToDictionary(m=>m.name);
            var contactRoot=root.Ship.Find(ContactRoot);
            var contacts=contactRoot?contactRoot.GetComponentsInChildren<MeshCollider>():new MeshCollider[0];
            Check("all ten authored cabinet and wall surfaces available",source.Count==Surfaces.Length);
            Check("two separate non-trigger wall contacts installed",contacts.Length==ContactSurfaces.Length&&contacts.All(c=>c.enabled&&!c.isTrigger&&!c.convex&&c.gameObject.layer==0));
            bool aligned=contacts.Length==ContactSurfaces.Length;
            foreach(var c in contacts){
                if(!source.TryGetValue(c.name,out var m)){aligned=false;continue;}
                aligned&=c.sharedMesh==m.sharedMesh;
                var b=m.sharedMesh.bounds;
                foreach(int x in new[]{-1,1})foreach(int y in new[]{-1,1})foreach(int z in new[]{-1,1}){
                    var p=b.center+Vector3.Scale(b.extents,new Vector3(x,y,z));
                    aligned&=Vector3.Distance(c.transform.TransformPoint(p),m.transform.TransformPoint(p))<.0001f;
                }
            }
            Check("contacts exactly follow existing visual mesh and transform",aligned);
            var actor=new GameObject("Cockpit report capsule fixture");SceneManager.MoveGameObjectToScene(actor,scene);
            var player=actor.AddComponent<PlayerController>();var cc=actor.GetComponent<CharacterController>();
            Camera Camera(string name){var go=new GameObject(name);SceneManager.MoveGameObjectToScene(go,scene);go.transform.SetParent(actor.transform,false);return go.AddComponent<Camera>();}
            player.InteriorCamera=Camera("Fixture interior");player.OrbitCamera=Camera("Fixture orbit");player.Initialize();player.SetExternal(false,false);player.InteriorCamera.enabled=player.OrbitCamera.enabled=false;
            mechanism.Player=actor.transform;mechanism.SetDocked(true,true);
            var probes=new List<MeshCollider>();var eyeObject=new GameObject("Cockpit visual clearance probe");SceneManager.MoveGameObjectToScene(eyeObject,scene);var eye=eyeObject.AddComponent<SphereCollider>();eye.radius=.07f;eyeObject.layer=8;
            // Query-only copies use layer 8, ignored by the shipping layer-9
            // controller. They cannot stop the baseline actor.
            foreach(var m in source.Values){var go=new GameObject(m.name+" query only");SceneManager.MoveGameObjectToScene(go,scene);go.transform.SetPositionAndRotation(m.transform.position,m.transform.rotation);go.transform.localScale=m.transform.lossyScale;go.layer=8;var c=go.AddComponent<MeshCollider>();c.sharedMesh=m.sharedMesh;probes.Add(c);}
            void Place(Vector3 p){cc.enabled=false;actor.transform.position=root.Ship.TransformPoint(p);actor.transform.rotation=root.Ship.rotation;cc.enabled=true;Physics.SyncTransforms();}
            float Penetration(Collider probe,Vector3 p){float maximum=0;foreach(var visual in probes)if(Physics.ComputePenetration(probe,p,Quaternion.identity,visual,visual.transform.position,visual.transform.rotation,out _,out float depth))maximum=Mathf.Max(maximum,depth);return maximum;}
            Vector3 Walk(string name,Vector3 start,Vector3 velocity,int frames,bool jump=false){
                Place(start);float vertical=jump?4.5f:0,maxBody=0,maxEye=0;int sideContacts=0;
                for(int i=0;i<frames;i++){
                    mechanism.Tick(.02f);Physics.SyncTransforms();if(cc.isGrounded&&vertical<0)vertical=-2;vertical-=14*.02f;
                    var flags=cc.Move(root.Ship.TransformDirection(new Vector3(velocity.x,vertical,velocity.z))*.02f);if((flags&CollisionFlags.Sides)!=0)sideContacts++;
                    maxBody=Mathf.Max(maxBody,Penetration(cc,actor.transform.position));maxEye=Mathf.Max(maxEye,Penetration(eye,actor.transform.position+Vector3.up*1.68f));
                }
                var end=root.Ship.InverseTransformPoint(actor.transform.position);
                walks.Add(D.M("name",name,"start",V(start),"end",V(end),"frames",frames,"sideContactFrames",sideContacts,"maximumBodyDepth",maxBody,"maximumEyeDepth",maxEye));
                Check(name+" camera stays outside authored furniture",maxEye<.001f);
                Check(name+" capsule respects visual surface within contact skin",maxBody<=cc.skinWidth+.006f);
                return end;
            }
            try{
                Physics.SyncTransforms();float controlDepth=0;
                var wall=probes.First(c=>c.name.StartsWith("CockpitWallReturnRight"));var vertices=wall.sharedMesh.vertices;var indices=wall.sharedMesh.triangles;
                for(int i=0;i<indices.Length;i+=3){var a=wall.transform.TransformPoint(vertices[indices[i]]);var b=wall.transform.TransformPoint(vertices[indices[i+1]]);var c=wall.transform.TransformPoint(vertices[indices[i+2]]);var normal=Vector3.Cross(b-a,c-a).normalized;
                    foreach(int side in new[]{-1,1})controlDepth=Mathf.Max(controlDepth,Penetration(eye,(a+b+c)/3+normal*side*.02f));
                }
                Check("visual detector catches deliberate wall intersection",controlDepth>.01f);
                foreach(int side in new[]{-1,1}){
                    foreach(float z in new[]{4.75f,4.95f,5.12f,5.365608f,5.91f,6.91f,7.25f}){
                        var end=Walk("side approach "+side+" z="+z,new Vector3(.5669675f*side,.06f,z),Vector3.right*side*4.1f,90);
                        Check("cabinet stops approach "+side+" z="+z,Mathf.Abs(end.x)<(z<5.3f?1.96f:1.49f)&&Mathf.Abs(end.x)>.75f&&end.y>-.1f);
                    }
                    var corner=Walk("rear corner diagonal "+side,new Vector3(.8f*side,.06f,4.85f),new Vector3(side,0,.6f).normalized*4.1f,75);
                    Check("rear corner stays in front of cabinet "+side,Mathf.Abs(corner.x)<1.49f);
                    var at=Walk("jump towards cabinet and wall "+side,new Vector3(1.1f*side,.06f,5.91f),Vector3.right*side*4.1f,110,true);
                    Check("wall stops jump into cupboard cavity "+side,Mathf.Abs(at.x)<1.9f&&at.y>-.1f);
                }
                foreach(float x in new[]{-.6f,0,.6f}){
                    var end=Walk("cockpit entry "+x,new Vector3(x,.06f,3.4f),Vector3.forward*1.5f,76);
                    Check("cockpit entry and seat approach remain clear "+x,end.z>5.5f&&end.y>-.1f);
                    end=Walk("cockpit exit "+x,new Vector3(x,.06f,5.65f),Vector3.back*1.5f,76);
                    Check("cockpit exit remains clear "+x,end.z<3.5f&&end.y>-.1f);
                }
                foreach(int side in new[]{-1,1}){
                    var p=new Vector3(.9f*side,.06f,5.7f);Place(p);player.ToggleSeat();
                    Check("seat interaction succeeds "+side,player.Seated&&!cc.enabled);
                    player.ToggleSeat();
                    Check("seat exit returns to clear approach "+side,!player.Seated&&cc.enabled&&Vector3.Distance(root.Ship.InverseTransformPoint(actor.transform.position),p)<.0001f&&Penetration(cc,actor.transform.position)<.001f);
                }
                // Start a fresh fixture at the report position, never move a live player.
                Place(new Vector3(.5669675f,-.015f,5.365608f));
                Check("reported standing point remains usable",Penetration(cc,actor.transform.position)<.001f);
                var rayOrigin=root.Ship.TransformPoint(new Vector3(.62575924f,1.6533251f,5.3629179f));
                var rayDirection=root.Ship.TransformDirection(new Vector3(.97986168f,-.19457759f,-.04484010f));
                bool hit=scene.GetPhysicsScene().Raycast(rayOrigin,rayDirection,out var reportHit,4,~((1<<8)|(1<<9)|(1<<12)),QueryTriggerInteraction.Ignore);
                Check("reported view contacts the visible wall before outer hull",hit&&contactRoot&&reportHit.collider.transform.IsChildOf(contactRoot)&&reportHit.collider.name=="CockpitWallReturnRight");
                File.WriteAllText(Path.Combine(directory,"reported-ray.json"),GameJson.Serialize(D.M("hit",hit,"surface",hit?reportHit.collider.name:"","distance",hit?reportHit.distance:0,"point",V(reportHit.point))));
                return checks.Where(c=>requireContacts||!D.S((Dictionary<string,object>)c,"name").StartsWith("two separate")&&!D.S((Dictionary<string,object>)c,"name").StartsWith("contacts exactly")).All(c=>D.B((Dictionary<string,object>)c,"pass"));
            }finally{
                mechanism.Player=oldPlayer;oldBody.enabled=bodyEnabled;
                foreach(var c in probes)Object.DestroyImmediate(c.gameObject);Object.DestroyImmediate(eyeObject);Object.DestroyImmediate(actor);
                File.WriteAllText(Path.Combine(directory,"cockpit-contact.json"),GameJson.Serialize(D.M("checks",checks,"walks",walks,"baselineDiagnostic",!requireContacts,"graphicsValidated",false,"syntheticOnly",true)));
            }
        }
    }
}
