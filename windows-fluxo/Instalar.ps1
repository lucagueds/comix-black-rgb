# Instala e APLICA o tema "Comix Black RGB Fluxo" so para o usuario atual (sem admin).
# Se der erro, a janela fica aberta mostrando a mensagem.
$ErrorActionPreference = 'Stop'
try {
    $src  = Split-Path -Parent $MyInvocation.MyCommand.Path
    $dest = Join-Path $env:LOCALAPPDATA 'Cursors\Comix Black RGB Fluxo'
    $anis = Get-ChildItem -Path $src -Filter '*.ani'
    if (-not $anis) { throw "Nenhum .ani encontrado em '$src'. Extraia o zip inteiro antes de executar." }
    New-Item -ItemType Directory -Force $dest | Out-Null
    $anis | Unblock-File -ErrorAction SilentlyContinue
    Copy-Item $anis.FullName $dest -Force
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
    if (-not (Test-Path "$key\Schemes")) { New-Item -Path "$key\Schemes" -Force | Out-Null }
    $paths = @()
    foreach ($r in $roles.GetEnumerator()) {
        $p = '%LOCALAPPDATA%\Cursors\Comix Black RGB Fluxo\' + $r.Value
        New-ItemProperty -Path $key -Name $r.Key -Value $p -PropertyType ExpandString -Force | Out-Null
        $paths += $p
    }
    Set-ItemProperty -Path $key -Name '(default)' -Value 'Comix Black RGB Fluxo'
    New-ItemProperty -Path "$key\Schemes" -Name 'Comix Black RGB Fluxo' -Value ($paths -join ',') -PropertyType ExpandString -Force | Out-Null
    if (-not ('CursorTheme.Native' -as [type])) {
        Add-Type -Namespace CursorTheme -Name Native -MemberDefinition '[DllImport("user32.dll")] public static extern bool SystemParametersInfo(int a, int b, System.IntPtr c, int d);'
    }
    [CursorTheme.Native]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 3) | Out-Null
    Write-Host 'Comix Black RGB Fluxo aplicado.' -ForegroundColor Green
} catch {
    Write-Host ''
    Write-Host 'ERRO ao instalar:' -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host ('Linha ' + $_.InvocationInfo.ScriptLineNumber + ': ' + $_.InvocationInfo.Line.Trim())
}
Write-Host ''
Read-Host 'Pressione Enter para fechar'
