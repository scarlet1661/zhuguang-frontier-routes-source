using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Wayfarer.ApplicationModel;

namespace Wayfarer.Editor
{
    [InitializeOnLoad]
    public static class GameSceneEntry
    {
        const string Menu="Wayfarer/Start editor in full game";
        const string SessionKey="Wayfarer.GameSceneEntry.StartupHandled";
        static string PreferenceKey=>"Wayfarer.FullGameStartup."+Application.dataPath;
        static double readyAfter;
        static GameSceneEntry()
        {
            // SessionState survives script reloads, but not an editor restart. Editing
            // a Lab scene must never cause a later compile to switch it away.
            if(Application.isBatchMode||SessionState.GetBool(SessionKey,false))return;
            SessionState.SetBool(SessionKey,true);
            if(!EditorPrefs.GetBool(PreferenceKey,false))return;
            readyAfter=EditorApplication.timeSinceStartup+2;
            EditorApplication.update+=Startup;
        }
        static void Startup()
        {
            if(EditorApplication.timeSinceStartup<readyAfter||EditorApplication.isCompiling||EditorApplication.isUpdating)return;
            EditorApplication.update-=Startup;
            // Skip this startup entirely if recovery/editing has made a scene dirty.
            // Do not surprise the user with a delayed switch when they later save.
            if(BackgroundBridge.BusyReason()!=null)return;
            try{Open();}
            catch(Exception e){Debug.LogWarning("Wayfarer scene entry: "+e.Message);}
        }
        static void Open()
        {
            string busy=BackgroundBridge.BusyReason();if(busy!=null)throw new Exception("Editor busy: "+busy);
            var asset=AssetDatabase.LoadAssetAtPath<SceneAsset>(GameBuild.ScenePath);
            if(!asset)throw new Exception("Full game scene missing");
            if(SceneManager.sceneCount!=1||SceneManager.GetActiveScene().path!=GameBuild.ScenePath)
                EditorSceneManager.OpenScene(GameBuild.ScenePath,OpenSceneMode.Single);
            EditorSceneManager.playModeStartScene=asset;
        }
        [MenuItem(Menu)]
        static void Toggle()
        {
            bool enabled=!EditorPrefs.GetBool(PreferenceKey,false);
            if(enabled){Configure();return;}
            EditorPrefs.SetBool(PreferenceKey,false);
            if(AssetDatabase.GetAssetPath(EditorSceneManager.playModeStartScene)==GameBuild.ScenePath)
                EditorSceneManager.playModeStartScene=null;
        }
        [MenuItem(Menu,true)]
        static bool ValidateToggle(){UnityEditor.Menu.SetChecked(Menu,EditorPrefs.GetBool(PreferenceKey,false));return BackgroundBridge.BusyReason()==null;}
        [Serializable] class Evidence
        {
            public bool enabledBefore,enabledAfter,sceneClean,cursorUnchanged,sceneAssetsUnchanged,gameBindingsPresent,playStarted;
            public string playSceneBefore,playSceneAfter,activeScene,utc;
            public SceneSetup[] previousSetup;
        }
        public static string Configure()
        {
            string busy=BackgroundBridge.BusyReason();if(busy!=null)throw new Exception("Editor busy: "+busy);
            string[] scenes={GameBuild.ScenePath,LabBuild.SceneDir+"/InteriorLab.unity",LabBuild.SceneDir+"/ExteriorLab.unity"};
            var hashes=scenes.Select(BackgroundBridge.Hash).ToArray();var cursor=Cursor.lockState;bool visible=Cursor.visible;
            string dir="Automation/GameSceneEntry/"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(dir);
            var evidence=new Evidence{enabledBefore=EditorPrefs.GetBool(PreferenceKey,false),playSceneBefore=AssetDatabase.GetAssetPath(EditorSceneManager.playModeStartScene),previousSetup=EditorSceneManager.GetSceneManagerSetup(),utc=DateTime.UtcNow.ToString("o")};
            File.WriteAllText(dir+"/before.json",JsonUtility.ToJson(evidence,true));
            Open();EditorPrefs.SetBool(PreferenceKey,true);
            var scene=SceneManager.GetActiveScene();var root=scene.GetRootGameObjects().Select(g=>g.GetComponent<GameRoot>()).FirstOrDefault(r=>r);
            evidence.enabledAfter=EditorPrefs.GetBool(PreferenceKey,false);evidence.playSceneAfter=AssetDatabase.GetAssetPath(EditorSceneManager.playModeStartScene);
            evidence.activeScene=scene.path;evidence.sceneClean=!scene.isDirty;evidence.cursorUnchanged=cursor==Cursor.lockState&&visible==Cursor.visible;
            evidence.sceneAssetsUnchanged=scenes.Select(BackgroundBridge.Hash).SequenceEqual(hashes);
            evidence.gameBindingsPresent=root&&root.Ship&&root.World&&root.Player&&root.UI&&root.Cargo&&root.Mechanism;
            evidence.playStarted=EditorApplication.isPlayingOrWillChangePlaymode;
            File.WriteAllText(dir+"/result.json",JsonUtility.ToJson(evidence,true));
            if(!evidence.enabledAfter||!evidence.sceneClean||!evidence.cursorUnchanged||!evidence.sceneAssetsUnchanged||!evidence.gameBindingsPresent||evidence.playStarted||evidence.activeScene!=GameBuild.ScenePath||evidence.playSceneAfter!=GameBuild.ScenePath)
                throw new Exception("Scene entry readback failed: "+dir);
            return dir;
        }
    }
}
