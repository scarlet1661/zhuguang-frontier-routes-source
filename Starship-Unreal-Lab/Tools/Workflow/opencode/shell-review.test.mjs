import assert from "node:assert/strict"
import { test } from "node:test"
import { fileURLToPath } from "node:url"
import path from "node:path"
import { localInspection } from "./development-review/shell-review.js"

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
