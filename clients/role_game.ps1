# Game role: small UDP, about 60 packets/s of 100 B both ways (48 kbit/s each way); needs iperf3 3.7+.
#   .\role_game.ps1 -Server 192.0.2.10 -Seconds 150
param(
  [Parameter(Mandatory=$true)][string]$Server,
  [Parameter(Mandatory=$true)][ValidateRange(1,600)][int]$Seconds,
  [string]$OutDir = "out"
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
& $iperf -c $Server -u -b 48k -l 100 -t $Seconds --bidir -J | Set-Content -Path (Join-Path $OutDir "game.json")
"done: $OutDir\game.json"
