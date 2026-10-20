using System;

namespace Wayfarer.Editor
{
    [Serializable] public class ShipData
    {
        public int schema;
        public PartData[] nodes;
        public MeshData[] meshes;
        public MaterialData[] materials;
        public TextureData[] textures;
        public ColliderData[] colliders;
    }
    [Serializable] public class PartData
    {
        public int id, parent, mesh, collisionLayer;
        public string name, sourcePath, bindingId, label, lightType;
        public float[] position, rotation, scale, textColor, lightColor;
        public int[] materials;
        public bool visible, exterior;
        public float textSize, energy, range, angle, partSeed;
    }
    [Serializable] public class MeshData { public int id; public SurfaceData[] surfaces; }
    [Serializable] public class SurfaceData
    {
        public string vertices, normals, uv, indices;
        public int vertexCount, indexCount;
    }
    [Serializable] public class MaterialData
    {
        public int id, albedo, normal, family = -1, detail_map = -1, fabric_map = -1, blanket_map = -1, normal_tex = -1, rough_tex = -1, paint_tex = -1;
        public string name, shader;
        public float[] color, emission;
        public float metallic, roughness, broad_variation, rough_variation, paint_bump, stain_strength;
        public bool transparent, doubleSided, approximation, patterned;
    }
    [Serializable] public class TextureData { public int id, width, height; public string file; }
    [Serializable] public class ColliderData
    {
        public int node;
        public string type, points;
        public bool disabled;
        public float[] size;
        public float radius, height;
    }
}
