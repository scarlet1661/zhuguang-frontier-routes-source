import assert from "node:assert/strict"
import { test } from "node:test"
import { fileURLToPath } from "node:url"
import path from "node:path"
import fs from "node:fs/promises"
import os from "node:os"
import { localInspection, routineAlternative } from "./development-review/shell-review.js"
import { queryLogs } from "./development-review/workspace-log.js"

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)),"../../..")
test("common project queries work in the project directory", async () => {
  for (const command of [
    "Get-ChildItem Tools/Workflow/relay | Select-Object Name,Length,LastWriteTime | Sort-Object LastWriteTime -Descending | Format-Table -AutoSize",
    'Get-ChildItem -Recurse -Path Tools/Workflow -Filter "*review*" | Select-Object FullName,Length | Format-List',
    "Get-ChildItem -Recurse -File Tools/Workflow | Where-Object { $_.Name -match 'helm|audit' } | Select-Object FullName,Length -First 20",
    "Get-Content 'Docs/开发入口.md' -Tail 40",
    "Test-Path -LiteralPath AGENTS.md",
  ]) assert.equal(await localInspection(root,{command,workdir:root}),true,command)
})
test("cook-log searches require one existing literal file and bounded output", async t => {
  const project = await fs.mkdtemp(path.join(os.tmpdir(),"zg-log-review-"))
  t.after(() => fs.rm(project,{recursive:true,force:true}))
  const file = "Automation/Evidence/K01HelmIntegration/native-r29b/logs/cook.log"
  await fs.mkdir(path.dirname(path.join(project,file)),{recursive:true})
  await fs.writeFile(path.join(project,file),"")
  const cmd = `Select-String -LiteralPath '${file}' -Pattern 'Launching zen utility|ZenServiceInstance' | Select-Object -Last 6`
  assert.equal(await localInspection(project,{command:cmd+" | Select-Object -ExpandProperty Line"}),true)
  for (const command of [cmd.replace("native-r29b","$r"),cmd.replace("native-r29b","missing"),
    cmd.replace("-Last 6","-Last 60000"),cmd+" | Out-File tmp",cmd+"; Get-Process",
    cmd.replace("native-r29b","../outside"),cmd+"\nGet-Process"])
    assert.equal(await localInspection(project,{command}),false,command)
})
test("execution, redirection, outside paths and other working directories stay interactive", async () => {
  for (const command of [
    "Get-Content ../AGENTS.md","Get-Content Docs/../AGENTS.md","Get-Content Docs/.env",
    'Get-Content "Docs/$env:USERPROFILE"',"Get-Content 'Docs/开发入口.md' > other.md",
    "Get-ChildItem Tools; Get-Process","Get-ChildItem Tools | Out-File output",
    "Get-ChildItem Tools | Where-Object { $_.Delete() }","Get-ChildItem Tools | Select-Object Name | iex",
    "Get-ChildItem Tools -Filter $x","git apply -","python -m pip install pillow",
  ]) assert.equal(await localInspection(root,{command}),false,command)
  assert.equal(await localInspection(root,{command:"Get-ChildItem Tools",workdir:".."}),false)
})

test("queries follow file scope across modules and reject private or linked inputs", async t => {
  const project = await fs.mkdtemp(path.join(os.tmpdir(),"zg-query-"))
  t.after(() => fs.rm(project,{recursive:true,force:true}))
  await fs.mkdir(path.join(project,"Server"))
  await fs.writeFile(path.join(project,"Server","events.log"),"start\nWarn ONE\nother\nwarn TWO\n")
  await fs.writeFile(path.join(project,"Server","check.txt"),"done")
  assert.equal(await localInspection(project,{workdir:"Server", command:"Select-String -Path 'events.log' -Pattern 'warn' | Select-Object -Last 2"}),true)
  const result = await queryLogs(project,{files:["Server/events.log","Server/check.txt"],terms:["warn","done"],last:true,limit:1,width:6})
  assert.equal(result.content,"Server/events.log\n4  warn T\n\nServer/check.txt\n1  done")
  for (const file of ["../other.log","Server/credentials.log","Server/../outside.log"])
    await assert.rejects(queryLogs(project,{files:[file]}))
  await fs.link(path.join(project,"Server","events.log"),path.join(project,"Server","alias.log"))
  await assert.rejects(queryLogs(project,{files:["Server/alias.log"]}))
})

test("routine host test commands get the isolated tool; mixed and external commands stay interactive", async () => {
  assert.match(await routineAlternative(root,{command:"python -m unittest discover -s Tools/SharedFreightLane"}),/project_dev_check/)
  for (const command of ["python -m unittest; git push","python -m pytest ../other","pip install example","Remove-Item Server/data.sqlite","git push"])
    assert.equal(await routineAlternative(root,{command}),undefined,command)
})
