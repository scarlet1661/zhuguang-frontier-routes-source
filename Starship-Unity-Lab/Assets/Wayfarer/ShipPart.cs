using UnityEngine;

namespace Wayfarer
{
    // Stable source identity; deliberately contains no Godot gameplay or save access.
    public sealed class ShipPart : MonoBehaviour
    {
        public string sourceId;
        public string sourcePath;
        public bool exterior;
        public bool sourceVisible;
    }
}
