# agy-call.ps1 - thin wrapper for the Gemini leg of the tri-model harness, and for the
# Claude Opus/Sonnet 5.5 models agy also offers (on the Google plan's usage, not Claude's).
# Shells to Google's Antigravity CLI (agy) non-interactively, logs every call
# to ~/.claude/tri-model/agy-usage.jsonl so the Ultra-vs-Pro decision has data.
#
# Usage:
#   agy-call.ps1 -Prompt "question"                    # default: hydrogen (medium)
#   agy-call.ps1 -Prompt "question" -Model carbon      # or carbon-high, hydrogen-low ...
#   agy-call.ps1 -Prompt "question" -Model neon        # the best model (pro = neon)
#   agy-call.ps1 -Prompt "q" -Cwd D:\some\repo         # give agy a workspace
#   agy-call.ps1 -PromptFile path\to\prompt.md         # long prompts via file
param(
    [string]$Prompt,
    [string]$PromptFile,
    [string]$Model = "hydrogen",
    [string]$Cwd,
    [string]$Effort,
    [int]$TimeoutMin = 5
)

$ErrorActionPreference = "Stop"

# Resolve the binary (PATH may not have refreshed in this shell)
$agy = Get-Command agy -ErrorAction SilentlyContinue
$agyExe = if ($agy) { $agy.Source } else { Join-Path $env:LOCALAPPDATA "agy\bin\agy.exe" }
if (-not (Test-Path $agyExe)) { Write-Error "agy not found. Install: https://antigravity.google/docs/cli/install"; exit 1 }

if ($PromptFile) { $Prompt = Get-Content $PromptFile -Raw }
if (-not $Prompt) { Write-Error "No prompt given (-Prompt or -PromptFile)"; exit 1 }

# Model aliases come from ONE table: ~/.claude/tri-model/gemini-models.json
# (alias -> exact agy model id). Change which model an alias means THERE.
# Each family has its own aliases: neon, carbon, hydrogen (+ -low/-medium/-high,
# -xhigh where offered). pro = neon. Orchestrator models: orchestrator (= Carbon),
# orchestrator-neon, orchestrator-argon. agy's Claude: opus, sonnet (+ -low/-medium/-high;
# bare = high). There is NO flash alias: Google retired
# Flash and no model stands in for it - the caller names the model it wants.
# A full model id passes through as given. Either way the id is checked against
# the live `agy models` list (cached 12h): if it is not offered, the call stops
# with an error and the live list. It never substitutes a different model.
$triDir = Join-Path $env:USERPROFILE ".claude\tri-model"
New-Item -ItemType Directory -Force $triDir | Out-Null

function Get-AgyModelIds([switch]$Refresh) {
    $cache = Join-Path $triDir "agy-models.txt"
    $fresh = (Test-Path $cache) -and ((Get-Date) - (Get-Item $cache).LastWriteTime).TotalHours -lt 12
    if ($Refresh -or -not $fresh) {
        $ErrorActionPreference = "Continue"
        $list = & $agyExe models 2>$null | Where-Object { $_ -match '^\S+\t' }
        $ErrorActionPreference = "Stop"
        if ($list) { Set-Content -Path $cache -Value $list -Encoding ascii }
    }
    if (Test-Path $cache) { Get-Content $cache | ForEach-Object { ($_ -split "`t")[0] } }
}

function Resolve-GeminiAlias([string]$alias) {
    $tablePath = Join-Path $triDir "gemini-models.json"
    $id = $alias
    if (Test-Path $tablePath) {
        $table = Get-Content $tablePath -Raw | ConvertFrom-Json
        $hit = $table.PSObject.Properties[$alias]
        if ($hit) { $id = $hit.Value }
    }
    if ($id -match '^(neon|carbon|hydrogen|pro|flash|opus|sonnet|orchestrator)(-|$)') {
        Write-Error "Alias '$alias' is not in $tablePath. Add it there."; exit 2
    }
    $live = @(Get-AgyModelIds)
    if ($live.Count -gt 0 -and $live -notcontains $id) { $live = @(Get-AgyModelIds -Refresh) }
    if ($live.Count -gt 0 -and $live -notcontains $id) {
        Write-Error ("Model '$id' (asked for as '$alias') is not offered by agy. Edit $tablePath. Live models: " + ($live -join ", "))
        exit 2
    }
    return $id
}

$resolved = Resolve-GeminiAlias $Model

# Two argv hazards on Windows: the ~32K CreateProcess ceiling ("filename or
# extension is too long"), and PowerShell 5.1 mangling embedded quotes and
# newlines in native args (the prompt silently truncates at the first bad
# char - observed as Gemini judging ~10-line fragments of long documents).
# agy's print mode READS workspace files, so anything that is not a short
# clean one-liner goes via file + bootstrap instead of argv.
if ($Prompt.Length -gt 4000 -or $Prompt -match '["\r\n]') {
    $promptDir = Join-Path $triDir "prompts"
    New-Item -ItemType Directory -Force $promptDir | Out-Null
    $promptPath = Join-Path $promptDir ("prompt-{0}.md" -f (Get-Date -Format "yyyyMMdd-HHmmss-fff"))
    Set-Content -Path $promptPath -Value $Prompt -Encoding utf8 -NoNewline
    $sendPrompt = "Read the file $promptPath in your workspace. It contains your complete task and all material. Follow it exactly and reply with the output it asks for - nothing else."
    $extraDir = $promptDir
} else {
    $sendPrompt = $Prompt
    $extraDir = $null
}

$agyArgs = @("--print", $sendPrompt, "--model", $resolved, "--output-format", "text", "--print-timeout", "$($TimeoutMin)m")
if ($Effort)   { $agyArgs += @("--effort", $Effort) }
if ($Cwd)      { $agyArgs += @("--add-dir", $Cwd) }
if ($extraDir) { $agyArgs += @("--add-dir", $extraDir) }

$t0 = Get-Date
$prevCwd = Get-Location
try {
    if ($Cwd) { Set-Location $Cwd }
    # Native stderr must not become a terminating error (agy logs to stderr)
    $ErrorActionPreference = "Continue"
    $output = & $agyExe @agyArgs 2>&1 | ForEach-Object { "$_" } | Out-String
    $code = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
} finally { Set-Location $prevCwd }
$secs = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)

# Usage log - evidence for the AI Pro vs Ultra decision
$entry = [ordered]@{
    ts           = (Get-Date -Format o)
    model        = $resolved
    prompt_chars = $Prompt.Length
    output_chars = $output.Length
    seconds      = $secs
    exit         = $code
    cwd          = "$Cwd"
    via_file     = [bool]$extraDir
    output_head  = $output.Substring(0, [Math]::Min(160, $output.Length)).Trim()
} | ConvertTo-Json -Compress
Add-Content -Path (Join-Path $triDir "agy-usage.jsonl") -Value $entry

Write-Output $output
exit $code
