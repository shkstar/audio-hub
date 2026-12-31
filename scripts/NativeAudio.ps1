param([ValidateSet("list","play","share","check")][string]$Mode,[string]$Device)
$ErrorActionPreference="Stop"
$cfg=Get-Content -LiteralPath "$PSScriptRoot\local.json" -Raw | ConvertFrom-Json
Add-Type -Path $cfg.naudio
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$enumerator=[NAudio.CoreAudioApi.MMDeviceEnumerator]::new()
function Get-NativeEndpoints {
    foreach ($flow in @("Render","Capture")) {
        foreach ($endpoint in $enumerator.EnumerateAudioEndPoints($flow,"Active")) {
            $name=$endpoint.FriendlyName
            if ($flow -eq "Capture" -and $name -ne "CABLE Output (VB-Audio Virtual Cable)") {continue}
            if ($flow -eq "Render" -and $name -match "Cable|Line 1|Virtual|Loopback") {continue}
            [PSCustomObject]@{name=$name;id=$endpoint.ID;source=($flow -eq "Capture")}
        }
    }
}
if ($Mode -eq "list") {ConvertTo-Json -InputObject @(Get-NativeEndpoints) -Compress;return}
Add-Type -ReferencedAssemblies @($cfg.naudio,'System.dll','System.Core.dll') -TypeDefinition (Get-Content "$PSScriptRoot\NativeAudio.cs" -Raw)
if ($Mode -eq "check") {return}
$target=@(Get-NativeEndpoints | Where-Object {$_.id -eq $Device -and $_.source -eq ($Mode -eq "share")})
if ($target.Count -ne 1) {throw "Endpoint unavailable"}
if ($Mode -eq "share" -and (Get-Process -Name jacktrip -ErrorAction SilentlyContinue)) {throw "Cable busy"}
[NativeStream]::Run($enumerator.GetDevice($Device),($Mode -eq "share"))
