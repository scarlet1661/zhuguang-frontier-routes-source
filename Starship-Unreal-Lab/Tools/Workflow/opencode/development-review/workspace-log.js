import fs from "node:fs/promises"
import path from "node:path"
import { createInterface } from "node:readline"
import { inspectionFile } from "./shell-review.js"

// Only literal search strings and line numbers cross this boundary. No shell evaluation.
export async function queryLogs(root, {files, terms = [], last = false, limit = 20, width = 200}, context = {}) {
  if (!Array.isArray(files) || !files.length || files.length > 8 ||
      !Array.isArray(terms) || terms.length > 16 || terms.some(t => typeof t !== "string" || !t.length || t.length > 128) ||
      !Number.isInteger(limit) || limit < 1 || limit > 100 || !Number.isInteger(width) || width < 1 || width > 500)
    throw Error("每次查询 1–8 个文件，可筛选最多 16 个词，每个文件返回 1–100 行。")
  const needles = terms.map(t => t.toLowerCase())
  const sections = []
  for (const file of new Set(files)) {
    if (!await inspectionFile(root,file)) throw Error("请选择工程内可读取的普通文本文件：" + file)
    const handle = await fs.open(path.join(root,file),"r")
    try {
      const size = (await handle.stat()).size
      if (size > 64 * 1024 * 1024) throw Error("文件超过 64 MiB，请用项目 grep 按位置查询。")
      const found = []
      if (size) {
        const stream = handle.createReadStream({end:size-1,autoClose:false,signal:context.signal})
        const lines = createInterface({input:stream,crlfDelay:Infinity})
        try {
          let n = 0
          for await (const line of lines) {
            n++
            if (needles.length && !needles.some(t => line.toLowerCase().includes(t))) continue
            found.push(n + "  " + line.slice(0,width))
            if (found.length > limit) found.shift()
            if (!last && found.length === limit) break
          }
        } finally { lines.close(); stream.destroy() }
      }
      sections.push(file + "\n" + (found.join("\n") || "无匹配行"))
    } finally { await handle.close() }
  }
  return {content:sections.join("\n\n")}
}
