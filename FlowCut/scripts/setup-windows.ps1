param([string]$TorchIndex = 'https://download.pytorch.org/whl/cu128', [string]$RuntimeId = 'v05')
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if ($RuntimeId -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$') { throw 'Invalid runtime ID' }
if (-not $env:FLOWCUT_HOME) { $env:FLOWCUT_HOME = Join-Path $HOME '.flowcut' }
$env:FLOWCUT_RUNTIME_ID = $RuntimeId
$env:HF_HOME = Join-Path $env:FLOWCUT_HOME 'cache/models'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $env:FLOWCUT_HOME 'cache/browsers'
$Runtime = Join-Path $env:FLOWCUT_HOME "runtimes/$RuntimeId"
$Python = Join-Path $Runtime 'venv/Scripts/python.exe'
function Invoke-Checked { param([string]$Command, [string[]]$Arguments)
  & $Command @Arguments
  if ($LASTEXITCODE -ne 0) { throw "$Command failed with exit $LASTEXITCODE" }
}
# Explicitly invoked by the user/agent during initialize or approved update only.
Invoke-Checked 'py' @('-3.11','-m','flowcut','initialize')
Invoke-Checked 'nvidia-smi' @()
Invoke-Checked 'ffmpeg' @('-version')
Invoke-Checked 'node' @('--version')
$Receipt = Join-Path $Runtime 'install-receipt.json'
if (Test-Path $Receipt) {
  if (-not (Test-Path $Python)) { throw 'Existing runtime is incomplete; diagnose it without silently reinstalling.' }
  Invoke-Checked $Python @('-m','pip','check')
  Write-Host "Shared runtime exists: $Runtime. No packages reinstalled."
} else {
  if (-not (Test-Path $Python)) { Invoke-Checked 'py' @('-3.11','-m','venv',(Join-Path $Runtime 'venv')) }
  if (-not (Test-Path (Join-Path $Runtime 'python-freeze.txt'))) {
    Invoke-Checked $Python @('-m','pip','install','torch','--index-url',$TorchIndex)
    Invoke-Checked $Python @('-m','pip','install','-r','requirements-gpu.txt')
    Invoke-Checked $Python @('-m','pip','check')
    & $Python -m pip freeze | Set-Content -Encoding UTF8 (Join-Path $Runtime 'python-freeze.txt')
    if ($LASTEXITCODE -ne 0) { throw 'pip freeze failed' }
  }
  if (-not (Test-Path (Join-Path $Runtime 'package.json'))) { Copy-Item 'package.json' (Join-Path $Runtime 'package.json') }
  if (-not (Test-Path (Join-Path $Runtime 'package-lock.json'))) { Invoke-Checked 'npm.cmd' @('--prefix',$Runtime,'install','--no-audit','--no-fund') }
  if (-not (Test-Path (Join-Path $Runtime 'browser-installed.txt'))) {
    Invoke-Checked (Join-Path $Runtime 'node_modules/.bin/playwright.cmd') @('install','chromium')
    Set-Content (Join-Path $Runtime 'browser-installed.txt') (Get-Date -Format o)
  }
  @{schema=1; runtime_id=$RuntimeId; installed=(Get-Date -Format o); torch_index=$TorchIndex} | ConvertTo-Json | Set-Content -Encoding UTF8 $Receipt
}
Invoke-Checked $Python @('-m','flowcut','doctor','--deep')
Write-Host 'Base package setup complete. HyperFrames upstream install and representative render qualification must still pass.'
