# Download role: iperf3 -R from the server. -Rate caps the bitrate (use on mobile data), e.g. 20M.
#   .\role_download.ps1 -Server 192.0.2.10 -Seconds 150 [-Rate 20M]
param(
  [Parameter(Mandatory=$true)][string]$Server,
  [Parameter(Mandatory=$true)][ValidateRange(1,600)][int]$Seconds,
  [string]$OutDir = "out",
  [ValidatePattern("^[0-9]+[KMG]?$")][string]$Rate = ""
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
$a = @("-c", $Server, "-R", "-t", $Seconds, "-J")
if ($Rate) { $a += @("-b", $Rate) }
& $iperf @a | Set-Content -Path (Join-Path $OutDir "download.json")
"done: $OutDir\download.json"
