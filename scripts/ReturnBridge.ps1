param([string]$SourceIP,[int]$ClientId,[string]$Ticks,[switch]$CheckOnly)
$ErrorActionPreference='Stop'
$config=Get-Content -LiteralPath "$PSScriptRoot\local.json" -Raw | ConvertFrom-Json
$dll=$config.naudio
Add-Type -Path $dll
Add-Type -ReferencedAssemblies @($dll,'System.dll','System.Core.dll') -TypeDefinition (Get-Content "$PSScriptRoot\ReturnBridge.cs" -Raw)
if($CheckOnly){[ReturnBridge]::SelfTest();return}
$proc=Get-Process -Id $ClientId
if($proc.Path -ne $config.jacktrip -or $proc.StartTime.ToUniversalTime().Ticks.ToString() -ne $Ticks){throw 'Client mismatch'}
try { [ReturnBridge]::Run($proc,(Join-Path $PSScriptRoot 'return-status.txt'),$config.server,$SourceIP) } finally { if(!$proc.HasExited){$proc.Kill()} }
