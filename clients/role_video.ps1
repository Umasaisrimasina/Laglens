# Video role: DASH-like chunks, one chunk (default 4M) every 4 s.
#   .\role_video.ps1 -Server 192.0.2.10 -Seconds 150
param(
  [Parameter(Mandatory=$true)][string]$Server,
  [Parameter(Mandatory=$true)][ValidateRange(1,600)][int]$Seconds,
  [string]$OutDir = "out",
  [ValidatePattern("^[0-9]+[KMG]?$")][string]$Chunk = "4M"
)
$ErrorActionPreference = "Stop"
if ($Server -notmatch "^[A-Za-z0-9._:-]+$") { throw "bad -Server" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
function Find-Tool($name) {
  $c = Get-Command $name -ErrorAction SilentlyContinue
  if ($c) { return $c.Source }
  $p = "C:\tools\iperf3\$name.exe"
  if (Test-Path $p) { return $p }
  throw "missing tool: $name (see clients\README.md)"
}
$iperf = Find-Tool "iperf3"
$end = (Get-Date).AddSeconds($Seconds)
$log = Join-Path $OutDir "video_chunks.log"; "" | Set-Content $log
while ((Get-Date) -lt $end) {
  $start = Get-Date
  & $iperf -c $Server -R -n $Chunk -J | Set-Content (Join-Path $OutDir "video_chunk_last.json")
  $ts = [DateTimeOffset]::new($start).ToUnixTimeSeconds()
  "$ts $LASTEXITCODE" | Add-Content $log
  $wait = 4 - ((Get-Date) - $start).TotalSeconds
  if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
}
"done: $log"
