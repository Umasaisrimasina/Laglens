# Call role: call-like probe, one ICMP echo every 20 ms (.NET Ping, no admin needed).
# Writes one RTT in ms per line to OutDir\call_rtt.txt. Example:
#   .\role_call.ps1 -Server 192.0.2.10 -Seconds 150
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
$ping = New-Object System.Net.NetworkInformation.Ping
$sw = [Diagnostics.Stopwatch]::StartNew()
$out = New-Object System.Collections.Generic.List[string]
$sent = 0
while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
  $t0 = $sw.ElapsedMilliseconds; $sent++
  try { $r = $ping.Send($Server, 1000) } catch { $r = $null }
  if ($r -and $r.Status -eq "Success") { $out.Add([string]$r.RoundtripTime) }
  $left = 20 - ($sw.ElapsedMilliseconds - $t0)
  if ($left -gt 0) { Start-Sleep -Milliseconds $left }
}
$out | Set-Content -Path (Join-Path $OutDir "call_rtt.txt")
"probe samples: $($out.Count) of $sent sent -> $OutDir\call_rtt.txt (1 ms resolution; Windows ping rounds to whole ms)"
