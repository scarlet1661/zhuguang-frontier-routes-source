using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Wayfarer.Editor
{
    // These commands run only when the user explicitly chooses a menu item.
    public static class ShipWorkshop
    {
        [MenuItem("Wayfarer/View/Exterior")]
        static void Exterior()=>Open("ExteriorLab",new Vector3(0,1,0),Quaternion.Euler(23,215,0),22);
        [MenuItem("Wayfarer/View/Interior cutaway")]
        static void Interior()=>Open("InteriorLab",new Vector3(0,1,0),Quaternion.Euler(35,215,0),15);
        [MenuItem("Wayfarer/View/Cockpit")]
        static void Cockpit()=>Open("InteriorLab",new Vector3(0,1.25f,7.3f),Quaternion.Euler(33,205,0),4);
        [MenuItem("Wayfarer/View/Habitat")]
        static void Habitat()=>Open("InteriorLab",new Vector3(0,1.25f,3.2f),Quaternion.Euler(42,225,0),5);
        [MenuItem("Wayfarer/View/Cargo")]
        static void Cargo()=>Open("InteriorLab",new Vector3(0,1.3f,-2.5f),Quaternion.Euler(42,225,0),5);
        [MenuItem("Wayfarer/View/Maintenance")]
        static void Maintenance()=>Open("InteriorLab",new Vector3(0,1.3f,-6.8f),Quaternion.Euler(42,225,0),5);
        [MenuItem("Wayfarer/Edit original ship prefab")]
        static void EditPrefab()=>AssetDatabase.OpenAsset(AssetDatabase.LoadAssetAtPath<GameObject>(LabBuild.Prefab));
        static void Open(string name,Vector3 pivot,Quaternion rotation,float size)
        {
            if(Application.isBatchMode)return;
            string path=LabBuild.SceneDir+"/"+name+".unity";
            if(PrefabStageUtility.GetCurrentPrefabStage()!=null)
            {
                Debug.Log("Exit Prefab Mode before switching workshop scenes.");return;
            }
            if(SceneManager.GetActiveScene().path!=path)
            {
                if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return;
                EditorSceneManager.OpenScene(path);
            }
            var view=SceneView.lastActiveSceneView;if(view!=null){view.LookAt(pivot,rotation,size,false,true);view.Repaint();}
        }
    }
}
