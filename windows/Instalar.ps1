# Instala e APLICA o tema "Comix Black RGB" so para o usuario atual (sem admin).
$ErrorActionPreference = 'Stop'
$src  = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = Join-Path $env:LOCALAPPDATA 'Cursors\Comix Black RGB'
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item (Join-Path $src '*.ani') $dest -Force
$roles = [ordered]@{
    'Arrow' = 'Arrow.ani'
    'Help' = 'Help2.ani'
    'AppStarting' = 'AppStarting.ani'
    'Wait' = 'Wait.ani'
    'Crosshair' = 'Crosshair.ani'
    'IBeam' = 'IBeam.ani'
    'NWPen' = 'NwPen.ani'
    'No' = 'No.ani'
    'SizeNS' = 'SizeNS.ani'
    'SizeWE' = 'SizeWE.ani'
    'SizeNWSE' = 'SizeNWSE.ani'
    'SizeNESW' = 'SizeNESW.ani'
    'SizeAll' = 'SizeAll.ani'
    'UpArrow' = 'UpArrow.ani'
    'Hand' = 'Hand.ani'
    'Pin' = 'Pin.ani'
    'Person' = 'Person.ani'
}
$key = 'HKCU:\Control Panel\Cursors'
$paths = @()
foreach ($r in $roles.GetEnumerator()) {
    $p = '%LOCALAPPDATA%\Cursors\Comix Black RGB\' + $r.Value
    New-ItemProperty -Path $key -Name $r.Key -Value $p -PropertyType ExpandString -Force | Out-Null
    $paths += $p
}
Set-ItemProperty -Path $key -Name '(default)' -Value 'Comix Black RGB'
New-ItemProperty -Path "$key\Schemes" -Name 'Comix Black RGB' -Value ($paths -join ',') -PropertyType ExpandString -Force | Out-Null
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SystemParametersInfo(int a,int b,System.IntPtr c,int d);'
[W.U]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 3) | Out-Null
Write-Host 'Comix Black RGB aplicado.'
