param([int]$StalePid=0,[switch]$StopOnly)
$ErrorActionPreference='Stop'
$config=Get-Content -LiteralPath "$PSScriptRoot\local.json" -Raw | ConvertFrom-Json
$exe=$config.jacktrip
$cli='-c 127.0.0.1 -B 4466 -P 4467 -R -T 48000 -F 256 -b 16 -n 2 -z -V --audiodevice "CABLE Output (VB-Audio Virtual Cable),Line 1 (Virtual Audio Cable)"'
function Assert-HubPath {
 $server=[ipaddress]::Parse($config.server)
 if($server.AddressFamily -ne 'InterNetwork'){throw 'Expected IPv4 LAN'}
 $path=Find-NetRoute -RemoteIPAddress $server.IPAddressToString
 foreach($entry in $config.sources.psobject.Properties){
  if($path.IPAddress -contains $entry.Name -and $path.InterfaceIndex -contains [int]$entry.Value -and $path.NextHop -contains '0.0.0.0'){
   $script:SourceIP=([ipaddress]::Parse($entry.Name)).IPAddressToString
   return
  }
 }
 throw 'No approved direct LAN route. Check the adapter and local configuration.'
}
$file=Join-Path $PSScriptRoot 'session.json'
$mutex=[Threading.Mutex]::new($false,'Local\AudioHubWindows4464')
try {
 try{$locked=$mutex.WaitOne(0)}catch [Threading.AbandonedMutexException]{$locked=$true}
 if(!$locked){throw 'Another Audio Hub operation is running'}
 if(!(Test-Path -LiteralPath $file)){ '{"client":0,"ticks":"0"}' | Set-Content -Encoding ascii -LiteralPath $file }
 $state=Get-Content $file -Raw|ConvertFrom-Json
 $clients=@(Get-CimInstance Win32_Process -Filter "Name='jacktrip.exe'")
 $ports=@(Get-NetUDPEndpoint | Where-Object LocalPort -eq 4466)
 if($clients.Count){
  if($clients.Count -ne 1 -or $clients[0].CommandLine.Trim() -ne ('"'+$exe+'" '+$cli) -or $state.client -ne $clients[0].ProcessId){throw 'Another JackTrip client exists. No duplicate started.'}
  $old=Get-Process -Id $state.client
  if($old.StartTime.ToUniversalTime().Ticks.ToString() -ne $state.ticks -or !$state.peerLog -or $ports.OwningProcess -notcontains $old.Id){throw 'Unverified existing client. No duplicate started.'}
  if($StopOnly){
   $old.Kill()
   if(!$old.WaitForExit(4500)){throw 'Client still running'}
   return
  }
  $log=Join-Path $PSScriptRoot $state.peerLog
  if($StalePid -ne $old.Id -and (Select-String -Path $log,"$log.err" -SimpleMatch 'Received Connection from Peer' -Quiet)){return}
  if((Get-Date)-$old.StartTime -lt [timespan]::FromSeconds(15)){throw 'Client still waiting for peer. Retry shortly.'}
  Assert-HubPath
  $old.Kill()
  if(!$old.WaitForExit(4000)){throw 'Waiting client has not exited'}
 }elseif($StopOnly){return}elseif($ports.Count){throw 'UDP 4466 is already in use'}
 for($i=0;$i -lt 4;$i++){
  if(!(Get-NetUDPEndpoint|Where-Object LocalPort -in 4464,4467)){break}
  Start-Sleep -Milliseconds 400
 }
 if($i -eq 4){throw 'Audio bridge ports busy'}
 Assert-HubPath
 $name='peer-'+[guid]::NewGuid().ToString('N')+'.log'
 $log=Join-Path $PSScriptRoot $name
 $child=Start-Process $exe -ArgumentList $cli -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError "$log.err" -PassThru
 $state.client=$child.Id
 $state.ticks=$child.StartTime.ToUniversalTime().Ticks.ToString()
 $state|Add-Member -NotePropertyName mode -NotePropertyValue Line1 -Force
 $state|Add-Member -NotePropertyName peerLog -NotePropertyValue $name -Force
 $argsBridge='-NoProfile -NonInteractive -File "'+$PSScriptRoot+'\ReturnBridge.ps1" -ClientId '+$child.Id+' -Ticks '+$state.ticks+' -SourceIP '+$SourceIP
 $relay=Start-Process "$PSHOME\powershell.exe" -ArgumentList $argsBridge -WindowStyle Hidden -RedirectStandardError "$log.bridge.err" -PassThru
 $state|Add-Member -NotePropertyName bridge -NotePropertyValue $relay.Id -Force
 $state|ConvertTo-Json|Set-Content "$file.tmp" -Encoding ascii
 [IO.File]::Replace("$file.tmp",$file,"$file.bak")
 Start-Sleep -Milliseconds 1400
 if($relay.HasExited -or $child.HasExited){throw 'Bridge launch failed'}
} catch {
 if($child -and !$child.HasExited){$child.Kill()}
 [Console]::Error.WriteLine($_.Exception.Message); exit 1 }
finally {if($locked){$mutex.ReleaseMutex()};$mutex.Dispose()}
