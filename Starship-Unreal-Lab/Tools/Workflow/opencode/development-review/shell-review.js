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

// Check the full original request, including all pipeline stages. The shell
// scanner's reduced resource strings alone omit the cwd and shell operators.
export async function localInspection(root, input) {
  if (typeof input?.command !== "string" || input.command.length > 1800 ||
      /[\r\n`&<>()@;\[\]?!%:\x00-\x08]/.test(input.command)) return false
  if (input.workdir && path.resolve(root,input.workdir).toLowerCase() !== root.toLowerCase()) return false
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
  return !!file && await safePath(root,file)
}
