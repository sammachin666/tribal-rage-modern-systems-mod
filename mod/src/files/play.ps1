# For Sarah. My first ever mod is dedicated to her.  (thx - machin.e)
# Starts the modded game: finds or mounts your Tribal Rage disc, points the game at it, runs it.
$ErrorActionPreference = 'Stop'
$game = Split-Path $PSScriptRoot -Parent
$stateFile = Join-Path $PSScriptRoot 'install.json'
$state = Get-Content -Raw $stateFile | ConvertFrom-Json
if (Get-Process TribalRage -ErrorAction SilentlyContinue) { 'Tribal Rage is already running.'; return }

function Find-Disc {
    Get-PSDrive -PSProvider FileSystem |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.Root 'Tribal Rage\data\UI\TITLE.AVI') } |
        Select-Object -First 1 -ExpandProperty Root
}

$disc = Find-Disc
if (-not $disc) {
    $iso = $state.iso
    if (-not $iso -or -not (Test-Path -LiteralPath $iso)) {
        $iso = (Read-Host 'Insert your Tribal Rage disc and press Enter, or drag your .iso file here').Trim().Trim('"')
    }
    if ($iso) {
        $iso = (Resolve-Path -LiteralPath $iso).ProviderPath
        if (-not (Get-DiskImage -ImagePath $iso).Attached) { Mount-DiskImage -ImagePath $iso | Out-Null }
        $state.iso = $iso
        $state | ConvertTo-Json | Set-Content $stateFile -Encoding UTF8
    }
    for ($try = 0; $try -lt 10 -and -not $disc; $try++) { $disc = Find-Disc; if (-not $disc) { Start-Sleep 1 } }
    if (-not $disc) { Write-Host 'No Tribal Rage disc found.'; exit 1 }
}

# The game keeps its settings in TribalRage.ini in the Windows folder, which Windows redirects here.
$ini = Join-Path $env:LOCALAPPDATA 'VirtualStore\Windows\TribalRage.ini'
$paths = [ordered]@{ Data_CD = (Join-Path $disc 'Tribal Rage\data'); Program = $game }
if (Test-Path $ini) {
    if (-not (Test-Path "$ini.before-mod")) { Copy-Item $ini "$ini.before-mod" }
    $lines = @(Get-Content $ini)
    if ($lines -notcontains '[Paths]') { $lines = @('[Paths]') + $lines }
    foreach ($key in $paths.Keys) {
        $line = "$key=$($paths[$key])"
        if ($lines -match "^$key=") { $lines = $lines | ForEach-Object { if ($_ -like "$key=*") { $line } else { $_ } } }
        else { $lines = $lines | ForEach-Object { $_; if ($_ -eq '[Paths]') { $line } } }
    }
} else {
    New-Item -ItemType Directory -Force (Split-Path $ini) | Out-Null
    $lines = @('[Paths]', "Data_CD=$($paths.Data_CD)", "Program=$($paths.Program)", '[Player]', 'Callsign=',
        '[Options]', 'SoundVol=10', 'GameSpeed=4', 'Shroud=1', 'Fog=1', 'AIPlayers=1', 'AlliedVictory=1',
        'FastUI=0', 'Voices=1', 'Music=10', 'AnimCursors=1')
}
$lines | Set-Content $ini -Encoding Default
$colours = Join-Path $PSScriptRoot 'colours.ps1'
& $colours      # start from your own colours, which the game remembers and puts back on a normal exit
$running = Start-Process (Join-Path $game 'TribalRage.exe') -WorkingDirectory $game -PassThru
# a hidden helper restores them again after the game ends, however it ends
Start-Process powershell -WindowStyle Hidden -ArgumentList ('-NoProfile -ExecutionPolicy Bypass -File "{0}" -WaitFor {1}' -f $colours, $running.Id)
