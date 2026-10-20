using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Wayfarer.ApplicationModel;
using Wayfarer.Presentation;
using Wayfarer.UI;
namespace Wayfarer.Editor
{
    public static class GameBuild
    {
        public const string ScenePath="Assets/Wayfarer/Scenes/Wayfarer.unity";
        public const string PrefabPath="Assets/Wayfarer/Game/WayfarerGame.prefab";
        static GameObject Asset(string path){var a=AssetDatabase.LoadAssetAtPath<GameObject>(path);if(!a)throw new Exception("Required source missing: "+path);return a;}
        static Transform Instance(string path,Transform parent,Scene scene){var g=(GameObject)PrefabUtility.InstantiatePrefab(Asset(path),scene);g.transform.SetParent(parent,false);return g.transform;}
        public static string Build()
        {
            if(File.Exists(ScenePath)||File.Exists(PrefabPath))throw new Exception("Game scene exists; edit it in place instead of regenerating over authoring.");
            var previous=SceneManager.GetActiveScene();var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Additive);SceneManager.SetActiveScene(previous);
            try{
                var go=new GameObject("Wayfarer");SceneManager.MoveGameObjectToScene(go,scene);var root=go.AddComponent<GameRoot>();
                root.Ship=Instance(LabBuild.Prefab,go.transform,scene);
                root.World=Instance(WorldImport.Output+"/OrbitalWorld.prefab",go.transform,scene);
                root.Stars=Instance(WorldImport.Output+"/SpacePresentation.prefab",go.transform,scene);
                root.Fixtures=Instance(WorldImport.Output+"/MissionFixtures.prefab",root.Ship,scene);
                root.Mechanism=root.Ship.gameObject.AddComponent<ShipPresentation>();root.Mechanism.motionData=AssetDatabase.LoadAssetAtPath<TextAsset>(WorldImport.Output+"/world-presentation.json");
                root.Cargo=go.AddComponent<CargoPresentation>();root.Cargo.palletPrototypes=Asset(WorldImport.Output+"/PayloadPrototypes.prefab");root.Cargo.casePrototypes=Asset(WorldImport.Output+"/CasePrototypes.prefab");root.Cargo.roverPrefab=Asset(WorldImport.Output+"/CargoRover.prefab");
                var font=AssetDatabase.LoadAssetAtPath<Font>("Assets/Wayfarer/Fonts/NotoSansSC.ttf");root.Cargo.font=font;
                var player=new GameObject("Player");player.transform.SetParent(go.transform,false);root.Player=player.AddComponent<PlayerController>();root.Player.World=root.World;
                root.Player.InteriorCamera=Camera("Interior camera",player.transform);root.Player.OrbitCamera=Camera("Orbit camera",go.transform);root.Player.InteriorCamera.enabled=false;
                root.Player.OrbitCamera.transform.position=new Vector3(-19,12,23);root.Player.OrbitCamera.transform.LookAt(Vector3.up);
                root.Player.OrbitCamera.tag="MainCamera";go.AddComponent<AudioListener>();
                root.UI=go.AddComponent<GameUI>();root.UI.font=font;
                Directory.CreateDirectory("Assets/Wayfarer/Game");AssetDatabase.Refresh();
                PrefabUtility.SaveAsPrefabAsset(go,PrefabPath);
                UnityEngine.Object.DestroyImmediate(go);PrefabUtility.InstantiatePrefab(Asset(PrefabPath),scene);
                if(!EditorSceneManager.SaveScene(scene,ScenePath))throw new Exception("Could not save the separate game scene");
                // Only new game files are saved. Do not save or switch the user's inspection scene.
                PlayerSettings.companyName="Wayfarer";PlayerSettings.productName="逐光：边境航线";PlayerSettings.runInBackground=true;
                EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(ScenePath,true),new EditorBuildSettingsScene("Assets/Wayfarer/Scenes/ExteriorLab.unity",false),new EditorBuildSettingsScene("Assets/Wayfarer/Scenes/InteriorLab.unity",false)};
                return ScenePath;
            }finally{if(previous.IsValid()&&previous.isLoaded)SceneManager.SetActiveScene(previous);EditorSceneManager.CloseScene(scene,true);}
        }
        public static string LinkInitialScene(string expectedHash)
        {
            if(string.IsNullOrEmpty(expectedHash)||BackgroundBridge.Hash(ScenePath)!=expectedHash)throw new Exception("Game scene changed; refusing to overwrite");
            var previous=SceneManager.GetActiveScene();var scene=EditorSceneManager.OpenScene(ScenePath,OpenSceneMode.Additive);SceneManager.SetActiveScene(previous);
            try{var roots=scene.GetRootGameObjects();if(roots.Length!=1||!roots[0].GetComponent<GameRoot>()||PrefabUtility.IsPartOfPrefabInstance(roots[0]))throw new Exception("Initial scene shape changed");
                string backup="Automation/Backups/initial-game-scene-"+Guid.NewGuid().ToString("N")+".unity";Directory.CreateDirectory("Automation/Backups");File.Copy(ScenePath,backup);
                UnityEngine.Object.DestroyImmediate(roots[0]);PrefabUtility.InstantiatePrefab(Asset(PrefabPath),scene);if(!EditorSceneManager.SaveScene(scene,ScenePath))throw new Exception("Could not save linked scene");return backup;
            }finally{SceneManager.SetActiveScene(previous);EditorSceneManager.CloseScene(scene,true);}
        }
        static Camera Camera(string name,Transform parent){var c=new GameObject(name).AddComponent<Camera>();c.transform.SetParent(parent,false);c.clearFlags=CameraClearFlags.SolidColor;c.backgroundColor=new Color(.002f,.004f,.009f);c.nearClipPlane=.06f;c.farClipPlane=30000;return c;}
    }
}
