using UnityEngine;
namespace Wayfarer.Presentation
{
    // Godot's authored hull skin used backface_collision=true. PhysX triangle
    // meshes are one-sided for contacts; queriesHitBackfaces only affects queries.
    // Keep an opposite-winding collision skin, without filling the cabin or
    // changing the artist-owned mesh/prefab. Each instance owns its mesh lifetime.
    public sealed class InnerHullCollision:MonoBehaviour
    {
        public MeshCollider Inner {get;private set;}
        Mesh owned;
        public void Build(MeshCollider outer)
        {
            if(Inner||!outer.sharedMesh||outer.convex)return;
            owned=Instantiate(outer.sharedMesh);owned.name=outer.sharedMesh.name+" interior contact";
            var triangles=owned.triangles;
            for(int i=0;i<triangles.Length;i+=3){int swap=triangles[i+1];triangles[i+1]=triangles[i+2];triangles[i+2]=swap;}
            owned.triangles=triangles;
            var child=new GameObject("Interior collision face");child.layer=gameObject.layer;child.transform.SetParent(transform,false);
            Inner=child.AddComponent<MeshCollider>();Inner.cookingOptions=outer.cookingOptions;Inner.sharedMesh=owned;Inner.sharedMaterial=outer.sharedMaterial;Inner.enabled=outer.enabled;
        }
        public static void Bind(Transform ship)
        {
            foreach(var part in ship.GetComponentsInChildren<ShipPart>(true)){
                if(string.IsNullOrEmpty(part.sourcePath)||!part.sourcePath.StartsWith("ExteriorHullCollision/"))continue;
                var outer=part.GetComponent<MeshCollider>();if(!outer||outer.convex)continue;
                var inner=part.GetComponent<InnerHullCollision>();if(!inner)inner=part.gameObject.AddComponent<InnerHullCollision>();inner.Build(outer);
            }
            // MAIN-118: authored structural pieces share the Fairing semantic root.
            // Explicit markers avoid recursively treating generated inner faces as skins.
            foreach(var piece in ship.GetComponentsInChildren<InnerHullCollision>(true)){
                var outer=piece.GetComponent<MeshCollider>();if(outer&&!outer.convex)piece.Build(outer);
            }
        }
        void OnDestroy(){if(owned){if(UnityEngine.Application.isPlaying)Destroy(owned);else DestroyImmediate(owned);}}
    }
}
