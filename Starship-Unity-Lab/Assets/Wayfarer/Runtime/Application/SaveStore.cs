using System;
using System.IO;
using System.Text;
using System.Security.Cryptography;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;
namespace Wayfarer.ApplicationModel
{
    // Own Unity save only. Construction and Load never search for Godot user files.
    public sealed class SaveStore
    {
        public readonly string PathName;
        public bool ReadOnly {get;private set;}
        public string Warning {get;private set;}="";
        string token;
        static string Digest(byte[] bytes){using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();}
        static string TextDigest(string text)=>Digest(Encoding.UTF8.GetBytes(text));
        string Token()=>File.Exists(PathName)?Digest(File.ReadAllBytes(PathName)):"";
        public SaveStore(string path){PathName=Path.GetFullPath(path);}
        static Map Decode(string text,bool legacy=false)
        {
            try{var envelope=GameJson.Parse(text) as Map;if(envelope==null)return null;
                if(legacy){if(D.N(envelope,"version")!=8)return null;}
                else if(D.S(envelope,"engine")!="unity"||D.N(envelope,"version")!=1)return null;
                string payload=D.S(envelope,"payload");if(TextDigest(payload)!=D.S(envelope,"sha256"))return null;
                var data=GameJson.Parse(payload) as Map;return GameSession.Valid(data)?data:null;
            }catch{return null;}
        }
        Map Read(string path){try{return File.Exists(path)?Decode(File.ReadAllText(path)):null;}catch(IOException){return null;}catch(UnauthorizedAccessException){return null;}}
        public Map Load()
        {
            try{
                token=Token();if(token==""&&!File.Exists(PathName+".bak"))return GameSession.Initial();
                if(token!=""){var header=GameJson.Parse(File.ReadAllText(PathName)) as Map;if(header!=null&&D.Number(D.Get(header,"version"))&&D.N(header,"version")>1){ReadOnly=true;Warning="存档来自较新版本，原文件已保护。";return GameSession.Initial();}}
                var data=Read(PathName);if(data!=null)return data;data=Read(PathName+".bak");if(data!=null){Warning="已载入上一份完整备份，原文件保留。";return data;}
                ReadOnly=true;Warning="存档无法校验，已停止写入。";
            }catch(Exception e) when(e is IOException||e is UnauthorizedAccessException||e is FormatException){ReadOnly=true;Warning="存档暂不可用，已停止写入。";}
            return GameSession.Initial();
        }
        public bool Persist(Map data)
        {
            if(ReadOnly||!GameSession.Valid(data))return false;
            try{
                Directory.CreateDirectory(Path.GetDirectoryName(PathName));
                // Coordinates simultaneous processes; optimistic token protects progress from older sessions.
                using(var gate=new FileStream(PathName+".lock",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
                    if(Token()!=token){Warning="另一实例已更新存档，请重新启动载入进度。";return false;}
                    string payload=GameJson.Serialize(data),text=GameJson.Serialize(D.M("engine","unity","version",1,"payload",payload,"sha256",TextDigest(payload)));
                    string tmp=PathName+".pending-"+Guid.NewGuid().ToString("N");
                    try{
                        byte[] bytes=Encoding.UTF8.GetBytes(text);using(var stream=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){stream.Write(bytes,0,bytes.Length);stream.Flush(true);}
                        if(Decode(File.ReadAllText(tmp))==null)throw new IOException("Staged save failed verification");
                        if(File.Exists(PathName)){
                            string backup=Read(PathName)!=null?PathName+".bak":PathName+".corrupt-"+Guid.NewGuid().ToString("N");
                            File.Replace(tmp,PathName,backup);
                        }else File.Move(tmp,PathName);
                        token=Token();Warning="";return true;
                    }finally{if(File.Exists(tmp))File.Delete(tmp);}
                }
            }catch(Exception e) when(e is IOException||e is UnauthorizedAccessException){Warning="保存失败，操作未生效；原进度保留。";return false;}
        }
        // Only called after an explicit in-game import button using the player's chosen path.
        // Source is read-only; a valid existing Unity campaign is never overwritten by import.
        public Map ImportLegacy(string selectedFile)
        {
            if(File.Exists(PathName)||File.Exists(PathName+".bak")){Warning="已有 Unity 进度，不能覆盖导入。";return null;}
            try{var data=Decode(File.ReadAllText(selectedFile),true);if(data==null){Warning="仅支持校验完整的 Godot v8 存档。";return null;}return Persist(data)?data:null;}
            catch(Exception e) when(e is IOException||e is UnauthorizedAccessException||e is ArgumentException){Warning="无法读取所选文件。";return null;}
        }
    }
}
