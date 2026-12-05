# Links skills\ameetfx into Claude Code's personal skills as "ameetfx" (re-run safe).
# Most people should use the plugin instead: /plugin marketplace add pandeyamitbiz/claude-video-effects-by-ameetpandey
$src = Join-Path $PSScriptRoot "skills\ameetfx"
$dst = Join-Path $env:USERPROFILE ".claude\skills\ameetfx"
if (Test-Path $dst) { (Get-Item $dst).Delete() }
New-Item -ItemType Junction -Path $dst -Target $src | Out-Null
Write-Host "installed: $dst -> $src"
