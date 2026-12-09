import path from "node:path"
import fs from "node:fs/promises"
import os from "node:os"
import { createHash } from "node:crypto"
import { createReadStream } from "node:fs"
import { execFile, spawn } from "node:child_process"

// Run only the reviewed photo/probe entry points. The private script directory
// also prevents a newly added project module from shadowing a Python import.
const scripts = {
  "Tools/blender_budget.py":"c85314063f155d1424c0a34fdeee5f34c7153463f8cf9167d7900788c1d28d3e",
  "Tools/Workflow/resource_budget.py":"108e70c02c6e7d4a9925e9a50a6303c986ccbddb7055c922a75db996184fcadf",
  "Tools/Workflow/blender_frame_boundary.py":"7dbf3d7ca4ab12f02e64e56031a35632b0e9c32c0480a20428eb0f40571af9b3",
  "Tools/K01HelmIntegration/offline/r24_cabin.py":"9f02193acb7e4008529741e4536a94159009682c2572c7aa6affa87396e12f33",
  "Tools/K01HelmIntegration/offline/preview.py":"5a7dc88aa8c8564ca86826ef4772a354d74f6121734379647f9c63d8b57cb393",
  "Tools/K01HelmIntegration/offline/r25_headset_probe.py":"b7b4d5da5f528b0dc4fb7dd8fdd003573eda9feca65232318ed84437c41864c7",
}
const cameras = new Set(["pilot","brow","whole","wall","joint","rear","overhead","feet","seat-deck","stick",
  "port","windscreen","wind-joint","wall-roots","door-top","door-shoe"])

// Aborting execFile directly on Windows ends Python before its Blender cleanup.
// Stop the owned tree and wait for taskkill before releasing the staging area.
async function runBlender(args,cwd,signal) {
  signal?.throwIfAborted()
  const child = spawn("C:/Users/A/AppData/Local/Programs/Python/Python313/python.exe",args,
    {cwd,windowsHide:true,stdio:["ignore","pipe","pipe"]})
  let stopping, reason, stdout = "", stderr = ""
  child.stdout.setEncoding("utf8").on("data", chunk=>{ stdout=(stdout+chunk).slice(-16384) })
  child.stderr.setEncoding("utf8").on("data", chunk=>{ stderr=(stderr+chunk).slice(-4096) })
  const completed = new Promise((resolve,reject) => {
    child.once("error",reject)
    child.once("close", code=>code === 0 ? resolve(stdout) : reject(Error((stderr || stdout || String(code)).slice(-1800))))
  })
  function stop(message) {
    if (stopping || child.exitCode !== null || !child.pid) return
    reason = message
    stopping = new Promise(resolve => execFile("C:/Windows/System32/taskkill.exe",
      ["/PID",String(child.pid),"/T","/F"],{windowsHide:true},resolve))
  }
  const cancel = () => stop("检修任务已取消")
  signal?.addEventListener("abort",cancel,{once:true})
  if (signal?.aborted) cancel()
  const timer = setTimeout(()=>stop("检修任务已超时"),2700000)
  try { return await completed }
  finally {
    clearTimeout(timer)
    signal?.removeEventListener("abort",cancel)
    if (stopping) { await stopping; throw Error(reason) }
  }
}

async function digest(file) {
  const hash = createHash("sha256")
  for await (const chunk of createReadStream(file)) hash.update(chunk)
  return hash.digest("hex")
}

async function existingViews(scene,views) {
  const folder = path.dirname(scene)
  const source = await digest(scene)
  const folders = await fs.readdir(folder,{withFileTypes:true})
  for (const dir of folders) {
    if (!dir.isDirectory() || !(dir.name === "renders" || dir.name === "renders-"+source.slice(0,12) ||
        /^opencode-views-[a-z0-9]{6}$/i.test(dir.name))) continue
    const candidate = path.join(folder,dir.name)
    const manifest = path.join(candidate,"frames.json")
    try {
      if ((await fs.realpath(manifest)).toLowerCase() !== manifest.toLowerCase()) continue
      const record = JSON.parse(await fs.readFile(manifest,"utf8"))
      if (record.sourceSHA256 !== source || !views.every(v => record.frames?.[v]?.sha256)) continue
      const matches = await Promise.all(views.map(async v => {
        const png = path.join(candidate,v+".png")
        return (await fs.realpath(png)).toLowerCase() === png.toLowerCase() && await digest(png) === record.frames[v].sha256
      }))
      if (matches.every(Boolean)) return candidate
    } catch (e) { if (e.code !== "ENOENT" && !(e instanceof SyntaxError)) throw e }
  }
}

export async function helmCheck(root, input, context) {
  const file = /^Automation\/Evidence\/K01HelmOffline\/(R24|R25)\/K01-\1\.blend$/.exec(input.entry)
  const views = input.argv ?? []
  const photo = input.mode === "helm-photo"
  if (!file || !Array.isArray(views) || views.length > cameras.size ||
      views.some(v => !cameras.has(v)) || new Set(views).size !== views.length ||
      (photo ? !views.length : views.length || file[1] !== "R25")) throw Error("请选择已审驾驶舱场景和固定机位")
  const scene = path.join(root,input.entry)
  if ((await fs.realpath(scene)).toLowerCase() !== scene.toLowerCase()) throw Error("场景路径已变化")
  if (photo) {
    const existing = await existingViews(scene,views)
    if (existing) return {content:"已核对场景与原机位图片哈希，复用：" + existing}
  }
  const tmp = await fs.mkdtemp(path.join(os.tmpdir(),"zg-opencode-helm-"))
  try {
    for (const [name,hash] of Object.entries(scripts)) {
      const data = await fs.readFile(path.join(root,name))
      if (createHash("sha256").update(data).digest("hex") !== hash) throw Error("脚本已改版，需要重新审查：" + name)
      const copy = path.join(tmp,name)
      await fs.mkdir(path.dirname(copy),{recursive:true})
      await fs.writeFile(copy,data)
    }
    const tools = path.join(tmp,"Tools")
    const offline = path.join(tools,"K01HelmIntegration/offline")
    let entry = path.join(offline,"r25_headset_probe.py")
    if (photo) {
      // Render to the staged directory and publish only the known images after success.
      entry = path.join(offline,"capture.py")
      await fs.writeFile(entry,[
        "import sys", "from pathlib import Path",
        "sys.path.insert(0,str(Path(__file__).parent))", "import r24_cabin as room",
        "room.CANDIDATE = Path(" + JSON.stringify(scene) + ")",
        "room.OUT = Path(" + JSON.stringify(tmp) + ")",
        "room.photograph(" + JSON.stringify(views) + ",False)",
      ].join("\n"))
    }
    const wrapper = path.join(tools,"blender_budget.py")
    const bootstrap = "import runpy,sys; sys.path.insert(0,"+JSON.stringify(tools)+"); sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
    const args = ["-I","-B","-c",bootstrap,wrapper,"--factory-startup","--disable-autoexec","--background",scene,"--python-exit-code","1","--python",entry]
    const stdout = await runBlender(args,tmp,context.signal)
    if (!photo) {
      const rows = stdout.split(/\r?\n/).filter(line=>line.startsWith("Crew headset | "))
      const expected = ["moulded ear housing","curved padded headband","hollow ear seal","stowed bracket","bracket screw"]
      const missing = expected.filter(name=>!rows.some(line=>line.startsWith("Crew headset | "+name+" {") && !line.trimEnd().endsWith("{}")))
      if (missing.length) throw Error("耳机检查未找到以下同名且有材质面的部件：" + missing.join(", "))
      return {content:rows.join("\n")}
    }
    const capture = path.join(tmp,"renders")
    const receipt = JSON.parse(await fs.readFile(path.join(capture,"frames.json"),"utf8"))
    if (!/^[a-f0-9]{64}$/.test(receipt.sourceSHA256)) throw Error("渲染回执缺失")
    const dest = await fs.mkdtemp(path.join(path.dirname(scene),"opencode-views-"))
    try {
      for (const name of [...views.map(v=>v+".png"),"frames.json"]) await fs.copyFile(path.join(capture,name),path.join(dest,name))
    } catch (err) { await fs.rm(dest,{recursive:true,force:true}); throw err }
    return {content:"已生成 " + views.length + " 个原机位及回执：" + dest}
  } finally { await fs.rm(tmp,{recursive:true,force:true}) }
}
