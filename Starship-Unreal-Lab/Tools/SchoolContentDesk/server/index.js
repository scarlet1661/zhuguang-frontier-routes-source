"use strict";
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {createHash, randomUUID} = require("node:crypto");
const readline = require("node:readline");
const info = {name: "zhuguang-work-order-test", version: "2.1.0"};
const idPattern = /^[A-Z0-9][A-Z0-9-]{0,63}$/;
const itemSchema = {type:"object", properties:{key:{type:"string"}, text:{type:"string"}}, required:["key","text"], additionalProperties:false};
function schema(properties, required=[]) {
  return {type:"object", properties, required, additionalProperties:false};
}
const writeInput = schema({id:{type:"string"},revision:{type:"string"},entries:{type:"array",minItems:1,items:itemSchema}},["id","revision","entries"]);
const tools = [
  {name:"read_content_order",description:"领取排在最前的待写工单，含玩法定案、事实、写作说明和草稿。传已知工单编号可核实提交。",inputSchema:schema({id:{type:"string"}}),annotations:{readOnlyHint:true}},
  {name:"save_content_draft",description:"保存本稿当前已写好的条目，可在下次读取工单时继续。entries 为当前草稿的全部条目。",inputSchema:writeInput},
  {name:"submit_content",description:"提交当前工单的完整中文稿，返回稿件指纹与待审状态。同一稿可以安全重试。",inputSchema:writeInput,annotations:{idempotentHint:true}},
  {name:"save_manuscript",description:"把工单之外的故事正文、散稿或设定原样保存在本机自由稿目录。一篇一名，修订保留旧版。收到回执后在聊天中简报，用户索取时再发原文。",inputSchema:schema({title:{type:"string"},text:{type:"string"}},["title","text"]),annotations:{idempotentHint:true}},
  {name:"read_manuscript",description:"按题名读取本机自由稿的最近版本；可传曾经收到的 sha256 读取指定版本。",inputSchema:schema({title:{type:"string"},sha256:{type:"string"}},["title"]),annotations:{readOnlyHint:true}}
];
const digest = data => createHash("sha256").update(data).digest("hex");

function createDesk(root) {
  function safeExisting(p) {
    const actual = fs.realpathSync.native(p);
    if(path.relative(p,actual)!=="") throw Error("工单路径指向其他位置");
    return p;
  }
  const shelf = name => safeExisting(path.join(root,name));
  function optional(p) {
    try {return JSON.parse(fs.readFileSync(safeExisting(p),"utf8"));}
    catch(e){if(e.code==="ENOENT")return null;throw e;}
  }
  function publish(p,obj,immutable,bytes) {
    if(immutable){
      const targetDir=path.dirname(p);
      const tmpDir=fs.mkdtempSync(path.join(path.dirname(targetDir),".writing-"));
      const tmpFile=path.join(tmpDir,path.basename(p));
      try{
        fs.writeFileSync(tmpFile,bytes??(JSON.stringify(obj,null,2)+"\n"),{flag:"wx",encoding:"utf8"});
        fs.renameSync(tmpDir,targetDir);
      }finally{
        if(fs.existsSync(tmpFile))fs.unlinkSync(tmpFile);
        if(fs.existsSync(tmpDir))fs.rmdirSync(tmpDir);
      }
      return;
    }
    const tmp = path.join(path.dirname(p),randomUUID()+".tmp");
    fs.writeFileSync(tmp,JSON.stringify(obj,null,2)+"\n",{flag:"wx",encoding:"utf8"});
    try {
      fs.renameSync(tmp,p);
    } finally {if(fs.existsSync(tmp))fs.unlinkSync(tmp);}
  }
  function get(id) {
    if(typeof id!=="string"||!idPattern.test(id))throw Error("工单编号无效");
    const p=path.join(shelf("工单"),id+".json");
    const raw=fs.readFileSync(safeExisting(p));
    const brief=JSON.parse(raw.toString("utf8"));
    if(brief.id!==id)throw Error("工单编号与清单不一致");
    const revision=digest(raw);
    const stem=id+"."+revision;
    return {brief,revision,final:path.join(shelf("待审"),stem,"文稿.json"),draft:path.join(shelf("草稿"),stem+".json")};
  }
  function view(order) {
    const delivered=optional(order.final);
    if(delivered)return {status:"已交待审",id:order.brief.id,revision:order.revision,sha256:delivered.contentSha256};
    const draft=optional(order.draft);
    return {status:"待写",revision:order.revision,brief:order.brief,draft:draft?.entries??[]};
  }
  function entriesFor(brief,rows,complete) {
    if(!Array.isArray(rows)||!rows.length||rows.length>brief.fields.length)throw Error("条目数量不符合工单");
    const byKey=new Map(brief.fields.map(f=>[f.key,f]));
    const values=new Map();
    for(const row of rows) {
      const field=byKey.get(row?.key);
      if(!field||values.has(row.key)||typeof row.text!=="string")throw Error("条目重名、未知或缺少文本");
      const text=row.text.trim().normalize("NFC");
      if(!text||[...text].length>field.maxChars)throw Error(row.key+" 为空或超过 "+field.maxChars+" 字");
      values.set(row.key,text);
    }
    if(complete&&values.size!==brief.fields.length)throw Error("缺少 "+brief.fields.filter(f=>!values.has(f.key)).map(f=>f.key).join("、"));
    return brief.fields.filter(f=>values.has(f.key)).map(f=>({key:f.key,text:values.get(f.key)}));
  }
  return function call(name,args={}) {
    if(name==="save_manuscript"||name==="read_manuscript"){
      const title=args.title;
      if(typeof title!=="string"||!title.trim()||title!==title.trim()||title.length>60||
         /[<>:"/\\|?*\x00-\x1f]/.test(title))throw Error("请用简短题名，勿填文件路径");
      const dir=path.join(safeExisting(root),"自由稿");
      const prefix="稿-"+title+"--";
      if(name==="save_manuscript"){
        if(typeof args.text!=="string"||!args.text.trim()||Buffer.byteLength(args.text)>1024*1024)throw Error("每份原稿须含正文，最多 1 MiB；长篇可按章节保存");
        fs.mkdirSync(dir,{recursive:true});
        safeExisting(dir);
        const sha256=digest(args.text);
        const relative=path.join("自由稿",prefix+sha256,"原文.md");
        const target=path.join(root,relative);
        if(!fs.existsSync(target)){
          try{publish(target,null,true,args.text);}
          catch(e){if(!fs.existsSync(target))throw e;}
        }
        if(digest(fs.readFileSync(safeExisting(target)))!==sha256)throw Error("本地稿件与指纹不符");
        return {title,sha256,status:"原文已存本机",file:relative};
      }
      if(args.sha256!==undefined&&(typeof args.sha256!=="string"||!/^[a-f0-9]{64}$/.test(args.sha256)))throw Error("稿件指纹无效");
      const names=fs.readdirSync(safeExisting(dir)).filter(n=>n.startsWith(prefix)&&/^[a-f0-9]{64}$/.test(n.slice(prefix.length)));
      if(!names.length)throw Error("未找到这个题名的原稿");
      const filename=args.sha256?prefix+args.sha256:names.map(n=>[n,fs.statSync(safeExisting(path.join(dir,n))).mtimeMs]).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))[0][0];
      const text=fs.readFileSync(safeExisting(path.join(dir,filename,"原文.md")),"utf8");
      const sha256=digest(text);
      if(filename!==prefix+sha256)throw Error("原稿内容与存档指纹不符");
      return {title,sha256,text};
    }
    if(name==="read_content_order"){
      if(args.id!==undefined)return view(get(args.id));
      for(const file of fs.readdirSync(shelf("工单")).filter(f=>f.endsWith(".json")).sort()) {
        const order=get(file.slice(0,-5));
        if(!optional(order.final))return view(order);
      }
      return {status:"暂无待写工单"};
    }
    if(name!=="submit_content"&&name!=="save_content_draft")throw Error("工具不存在");
    const order=get(args.id);
    if(args.revision!==order.revision)throw Error("工单版本已变，请重新领取");
    const final=name==="submit_content";
    const entries=entriesFor(order.brief,args.entries,final);
    const contentSha256=digest(JSON.stringify(entries));
    const data={id:order.brief.id,revision:order.revision,status:final?"待主开发审阅":"草稿",contentSha256,entries};
    function existingReceipt(){
      const existing=optional(order.final);
      if(!existing)return null;
      if(final&&existing.contentSha256===contentSha256)return view(order);
      throw Error("这版工单已经交稿。返修由主开发更新工单后再写");
    }
    const existing=existingReceipt();
    if(existing)return existing;
    try{publish(final?order.final:order.draft,data,final);}
    catch(e){if(final&&optional(order.final))return existingReceipt();throw e;}
    return final?view(order):{status:"已存草稿",id:order.brief.id,count:entries.length};
  };
}
function serve() {
  const call=createDesk(path.join(os.homedir(),"Documents","ChatGPT","游戏","交付包","学校Claude-内容工单"));
  const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
  rl.on("line",line=>{
    let q;
    try{q=JSON.parse(line);}catch{return;}
    if(q.id===undefined)return;
    let result,error;
    if(q.method==="initialize"){
      const versions=["2025-11-25","2025-06-18","2025-03-26","2024-11-05"];
      result={protocolVersion:versions.includes(q.params?.protocolVersion)?q.params.protocolVersion:versions[0],serverInfo:info,capabilities:{tools:{}},instructions:"《逐光》学校写作台。工单正文用 submit_content；自由创作的故事、地点和设定原文用 save_manuscript 按篇保存。收到本机回执才说已存档。直接在聊天中简报，用户索取时用 read_manuscript 回复原文。"};
    }else if(q.method==="ping")result={};
    else if(q.method==="tools/list")result={tools};
    else if(q.method==="tools/call"){
      try{result={content:[{type:"text",text:JSON.stringify(call(q.params?.name,q.params?.arguments??{}))}]};}
      catch(e){result={isError:true,content:[{type:"text",text:e.message}]};}
    }else error={code:-32601,message:"Unknown method"};
    process.stdout.write(JSON.stringify({jsonrpc:"2.0",id:q.id,...(error?{error}:{result})})+"\n");
  });
}
serve();
