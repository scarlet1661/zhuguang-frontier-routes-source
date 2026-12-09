import path from "node:path"
import fs from "node:fs/promises"

const target = /^(?:(?:Server|Plugins|Docs|Tools|Automation)(?:\/[\p{L}\p{N} _.-]+)*|AGENTS\.md)$/u
const privatePath = /(?:^|\/)(?:\.|Saved|PlayerData|SaveGames|Accounts|WorkRelay)(?:\/|$)|(?:secret|passw(?:or)?d|\.env|credential|\.pem|\.pfx|\.key|auth\.json|token)/i
const display = /^(?:Select-Object (?:-First \d{1,4}|-Last \d{1,4}|(?:Name|FullName|Length|LastWriteTime|Extension|Mode)(?:,(?:Name|FullName|Length|LastWriteTime|Extension|Mode))*(?: -(?:First|Last) \d{1,4})?)|Sort-Object (?:Name|LastWriteTime|Length)(?: -Descending)?|Format-List|Format-Table(?: -AutoSize)?(?: -Wrap)?|Format-Wide -Column [1-8]|Select-String -SimpleMatch '[\p{L}\p{N} _.-]{1,64}')$/iu

async function safePath(root, value) {
  const relative = value.replaceAll("\\", "/")
  if (!target.test(relative) || privatePath.test(relative) ||
      relative.split("/").some(p => p.startsWith(".") || /[ .]$/.test(p) || /^(con|prn|aux|nul|com\d|lpt\d)(?:\.|$)/i.test(p))) return false
  const file = path.join(root, relative)
  try {
    return (await fs.realpath(file)).toLowerCase() === file.toLowerCase()
  } catch { return false }
}

// Authorize the complete operation on a checked file, independent of the build or log name.
const textSearch = /^Select-String +-(?:LiteralPath|Path) +(['"])([^'"$`\r\n]+)\1 +(?:-SimpleMatch +)?-Pattern +'[\p{L}\p{N} _.:-]{1,80}(?:\|[\p{L}\p{N} _.:-]{1,80}){0,15}' +\| +Select-Object +-(?:First|Last) +[1-9]\d{0,2}(?: +\| +Select-Object +-ExpandProperty +Line)?(?: +\| +Out-String)?$/iu

export async function inspectionFile(root, name) {
  if (typeof name !== "string" || !/\.(?:txt|log|csv|md|cpp|h|py|js|ts)$/i.test(name) || !await safePath(root,name)) return false
  const s = await fs.stat(path.join(root,name))
  return s.isFile() && s.nlink === 1
}

// A blocked command is never executed through this path. Give the agent a bounded
// alternative before asking the user. Keep mixed commands and external targets interactive.
export async function routineAlternative(root,input) {
  const command = input?.command?.trim()
  if (!command || command.length > 8000 || /[;&<>`]|(?:^|[\s'"])(?:[a-z]:|\.\.[\\/]|[\\/]{2})|\$env:|(?:credential|secret|\.env|auth\.json|SaveGames|PlayerData)/i.test(command)) return
  const sub = path.relative(root,path.resolve(root,input.workdir || ".")).replaceAll("\\","/")
  if (sub && !await safePath(root,sub)) return
  if (/^(?:py(?: -3)?|python3?) +(?:-B +)?-m +(?:py_compile|compileall|unittest|pytest)(?: +[\w./ -]+)?$/i.test(command))
    return "请用 project_dev_check 执行这次离线编译或测试。按工程根目录填写 entry 和依赖；需要原参数时用 offline-command 和 argv。"
  if (/^(?:cmake +--build |ctest(?: |$)|g\+\+ +-)[\w./ +=-]*$/i.test(command))
    return "请用 project_dev_check 的 offline-command 执行工程编译或测试，或用 ue-compile 检查 UE 模块源码。"
  const segments = command.split(/\r?\n/).map(s=>s.trim()).filter(Boolean)
  if (segments.length && segments.every(line => /^(?:Select-String|Get-Content)\s/i.test(line)) &&
      segments.every(line => !/\|\s*(?!Select-Object\b|ForEach-Object\b|Out-String\b|$)[a-z]+-/i.test(line)) &&
      segments.every(line => /(?:^|[\s'"])(?:Automation|Server|Tools|Docs|Plugins)[\\/]/i.test(line)))
    return "这是工作区文本查询。用 glob 解出具体文件，再用 project_log_query 一次读取，files 可填多份日志；terms、limit、last 和 width 分别控制关键字、行数、首尾和截断。"
}

// Check the full original request, including all pipeline stages. The shell
// scanner's reduced resource strings alone omit the cwd and shell operators.
export async function localInspection(root, input) {
  if (typeof input?.command !== "string" || input.command.length > 1800 || /[\r\n]/.test(input.command)) return false
  const cwd = path.resolve(root,input.workdir || ".")
  const sub = path.relative(root,cwd).replaceAll("\\","/")
  if (sub && !await safePath(root,sub)) return false
  const rooted = name => sub ? sub + "/" + name : name
  const search = textSearch.exec(input.command.trim())
  if (search) return inspectionFile(root, rooted(search[2]))
  if (/[`&<>()@;\[\]?!%:\x00-\x08]/.test(input.command)) return false
  const [source,...pipeline] = input.command.trim().split(/\s+\|\s+/)
  const nameFilter = /^Where-Object\s+\{\s*\$_\.Name\s+-match\s+'[\p{L}\p{N}_. -]+(?:\|[\p{L}\p{N}_. -]+)*'\s*\}$/iu
  if (!pipeline.every(stage => display.test(stage) || nameFilter.test(stage))) return false
  const words = source.match(/"[^"]*"|'[^']*'|[^\s'"]+/g) ?? []
  if (words.join(" ") !== source) return false
  const cmd = (words.shift() || "").toLowerCase()
  if (!["get-childitem","get-content","get-item","test-path"].includes(cmd)) return false
  let file
  const unquote = s => s?.replace(/^"(.*)"$|^'(.*)'$/,(_,a,b)=>a ?? b)
  while (words.length) {
    const word = words.shift(), flag = word.toLowerCase()
    if (cmd === "get-childitem") {
      if (["-name","-file","-directory","-recurse"].includes(flag)) continue
      if (flag === "-filter" && /^[\p{L}\p{N}_.*-]+$/u.test(unquote(words[0]) ?? "")) { words.shift(); continue }
      if (flag === "-depth" && /^\d$/.test(words[0])) { words.shift(); continue }
    }
    if (cmd === "get-content") {
      if (["-totalcount","-tail"].includes(flag) && /^\d{1,4}$/.test(words[0])) { words.shift(); continue }
      if (flag === "-encoding" && /^utf8$/i.test(words[0])) { words.shift(); continue }
    }
    if (flag === "-erroraction" && /^SilentlyContinue$/i.test(words[0])) { words.shift(); continue }
    if (file || (flag.startsWith("-") && !["-path","-literalpath"].includes(flag))) return false
    file = unquote(flag.startsWith("-") ? words.shift() : word)
  }
  return !!file && await safePath(root,rooted(file))
}
