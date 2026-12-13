# Quick run: Enter -> IDLE wait -> 4 parallel curl.exe downloads for LOAD seconds -> DONE. Loops.
# The VM operator presses Enter in the VM and calls the run; press Enter here at the same moment.
# Ctrl-C stops any running downloads. No network tests run at import time.
#   .\quick_run.ps1 [-Idle 10] [-Load 30]
param(
  [ValidateRange(0,600)][int]$Idle = 10,
  [ValidateRange(1,600)][int]$Load = 30,
  [ValidateRange(1,16)][int]$Streams = 4
)
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$url = "https://speed.cloudflare.com/__down?bytes=300000000"
$curl = Get-Command curl.exe -ErrorAction SilentlyContinue
if (-not $curl) { throw "missing tool: curl.exe (Windows 10/11 includes it)" }

function Show-Count($label, $secs) {
  for ($i = $secs; $i -ge 1; $i--) {
    Write-Host ("{0}  {1,3}" -f $label, $i) -ForegroundColor Cyan
    Start-Sleep -Seconds 1
  }
}

$run = 0
while ($true) {
  $run++
  [void](Read-Host "Run $run - press Enter when the VM operator calls it (Ctrl-C to quit)")
  $procs = @()
  try {
    Show-Count "IDLE" $Idle
    for ($n = 0; $n -lt $Streams; $n++) {
      $procs += Start-Process -FilePath $curl.Source -ArgumentList @("-s", "-o", "NUL", $url) -WindowStyle Hidden -PassThru
    }
    Write-Host ("LOAD started, PIDs: " + (($procs | ForEach-Object { $_.Id }) -join ", ")) -ForegroundColor Yellow
    Show-Count "LOAD" $Load
  } finally {
    foreach ($p in $procs) {
      if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
    }
  }
  Write-Host "DONE" -ForegroundColor Green
}
