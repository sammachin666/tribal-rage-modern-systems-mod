# For Sarah. My first ever mod is dedicated to her.  (thx - machin.e)
# Installs the mod into a new folder using your own copy of Tribal Rage 1.02,
# or adds the cutscenes to an existing install. Nothing on your disc is modified.
param(
    [string]$Source,            # disc image (.iso), disc drive, or folder holding the 1.02 game
    [string]$InstallDir,
    [switch]$Cutscenes,         # convert the cutscenes (slow; needs ffmpeg)
    [string]$Ffmpeg,            # path to ffmpeg.exe
    [switch]$Shortcut           # also put a shortcut to the game on the desktop
)
$ErrorActionPreference = 'Stop'
trap { "ERROR: $($_.Exception.Message)"; exit 1 }
$here = $PSScriptRoot
$data = Get-Content -Raw (Join-Path $here 'patches.json') | ConvertFrom-Json

function Read-Answer($question, $default) {
    $a = Read-Host $(if ($default) { "$question [$default]" } else { $question })
    if ($a) { $a.Trim().Trim('"') } else { $default }
}

function Find-GameFolder($path) {
    foreach ($p in $path, (Join-Path $path 'Tribal Rage')) {
        if ((Test-Path -LiteralPath (Join-Path $p 'TribalRage.exe')) -and (Test-Path -LiteralPath (Join-Path $p 'data'))) { return $p }
    }
}

function Test-Indeo($file) {
    $buffer = New-Object byte[] 65536
    $stream = [IO.File]::OpenRead($file)
    try { $count = $stream.Read($buffer, 0, $buffer.Length) } finally { $stream.Close() }
    $text = [Text.Encoding]::GetEncoding(28591).GetString($buffer, 0, $count)
    $i = $text.IndexOf('vids', [StringComparison]::Ordinal)
    if ($i -lt 0) { return $false }
    $j = $text.IndexOf('strf', $i, [StringComparison]::Ordinal)
    ($j -ge 0) -and ($j + 28 -le $text.Length) -and ($text.Substring($j + 24, 4) -ceq 'IV32')
}

function Write-Exe($original, $target, $movies) {
    $bytes = [IO.File]::ReadAllBytes($original)
    [Array]::Resize([ref]$bytes, [int]$data.size)
    $edits = @($data.edits)
    if ($movies) { $edits += $data.cutscenes }
    foreach ($e in $edits) {
        $offset = [int]$e[0]; $hex = [string]$e[1]
        for ($k = 0; $k -lt $hex.Length; $k += 2) { $bytes[$offset + $k / 2] = [Convert]::ToByte($hex.Substring($k, 2), 16) }
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    $hash = -join ($sha.ComputeHash($bytes) | ForEach-Object { $_.ToString('x2') })
    $want = if ($movies) { $data.sha256Cutscenes } else { $data.sha256 }
    if ($hash -ne $want) { throw 'The patched game did not come out as expected. Nothing was written.' }
    [IO.File]::WriteAllBytes($target, $bytes)
}

function Save-State($movies) {
    @{ version = $data.version; cutscenes = $movies; iso = $iso } | ConvertTo-Json | Set-Content $stateFile -Encoding UTF8
}

function Get-Seconds($file) {
    $ErrorActionPreference = 'Continue'      # ffmpeg writes its report to the error stream
    $info = & $Ffmpeg -hide_banner -i $file 2>&1 | Out-String
    if ($info -notmatch 'Duration: (\d+):(\d+):([\d.]+)') { throw "ffmpeg could not read $file" }
    [int]$Matches[1] * 3600 + [int]$Matches[2] * 60 + [double]::Parse($Matches[3], [Globalization.CultureInfo]::InvariantCulture)
}

function Start-Ffmpeg($arguments) {
    $info = New-Object Diagnostics.ProcessStartInfo $Ffmpeg, $arguments
    $info.UseShellExecute = $false
    $process = [Diagnostics.Process]::Start($info)
    try { $process.PriorityClass = 'BelowNormal' } catch {}
    $process
}

# Cinepak encoding is very slow and uses one processor core, so the videos are cut into short
# pieces which are encoded side by side and then joined again, with the original sound.
function Convert-Videos($videos, $work) {
    $length = 4                         # seconds per piece (the videos run at 15 frames a second)
    $pieces = New-Object Collections.Generic.List[object]
    $plan = @(); $n = 0
    foreach ($video in $videos) {
        $count = [Math]::Max(1, [int][Math]::Ceiling((Get-Seconds $video.FullName) / $length - 0.001))
        $parts = @()
        for ($k = 0; $k -lt $count; $k++) {
            $out = Join-Path $work ('v{0}_{1:d3}.avi' -f $n, $k)
            # pick frames by number (seeking is inaccurate in these files); fps=15 fills skipped frames
            $range = "start_frame=$($k * $length * 15)"
            if ($k -lt $count - 1) { $range += ":end_frame=$(($k + 1) * $length * 15)" }
            $pieces.Add(('-v error -y -i "{0}" -map 0:v:0 -an -vf "fps=15,trim={1},setpts=PTS-STARTPTS" -c:v cinepak -pix_fmt rgb24 -max_strips 1 -max_extra_cb_iterations 0 "{2}"' -f
                $video.FullName, $range, $out))
            $parts += $out
        }
        $plan += , @{ Video = $video; Parts = $parts; Number = $n }; $n++
    }
    $slots = [Math]::Max(1, [Environment]::ProcessorCount - 1)
    "Converting $($videos.Count) videos in $($pieces.Count) pieces, $slots at a time..."
    $running = New-Object Collections.Generic.List[object]
    $next = 0; $done = 0; $shown = -1; $clock = [Diagnostics.Stopwatch]::StartNew()
    try {
        while ($done -lt $pieces.Count) {
            while ($next -lt $pieces.Count -and $running.Count -lt $slots) { $running.Add((Start-Ffmpeg $pieces[$next])); $next++ }
            Start-Sleep -Milliseconds 300
            foreach ($process in @($running | Where-Object HasExited)) {
                if ($process.ExitCode -ne 0) { throw 'ffmpeg failed while converting a video.' }
                [void]$running.Remove($process); $done++
            }
            $percent = [int][Math]::Floor(100 * $done / $pieces.Count)
            if ($percent -ge $shown + 5 -or ($done -eq $pieces.Count)) {
                $shown = $percent
                '  {0,3}%   {1:mm\:ss} elapsed' -f $percent, $clock.Elapsed
            }
        }
    } finally {
        foreach ($process in $running) { if (-not $process.HasExited) { $process.Kill() } }
    }
    # join everything first, and only then replace the originals, so a failure changes nothing
    foreach ($item in $plan) {
        $list = Join-Path $work "list$($item.Number).txt"
        [IO.File]::WriteAllLines($list, [string[]]($item.Parts | ForEach-Object { "file '$((Split-Path $_ -Leaf))'" }))
        $item.Joined = Join-Path $work "joined$($item.Number).avi"
        $process = Start-Ffmpeg ('-v error -y -f concat -safe 0 -i "{0}" -i "{1}" -map 0:v:0 -map 1:a? -c copy "{2}"' -f $list, $item.Video.FullName, $item.Joined)
        $process.WaitForExit()
        if ($process.ExitCode -ne 0) { throw 'ffmpeg failed while joining a video.' }
    }
    foreach ($item in $plan) { Move-Item -LiteralPath $item.Joined -Destination $item.Video.FullName -Force }
}

"Tribal Rage - Modern Systems Mod $($data.version)"
''
if (Get-Process TribalRage -ErrorAction SilentlyContinue) { throw 'Close Tribal Rage first.' }

# An existing install: this script sits in <install>\mod
$existing = Join-Path $here 'install.json'
if (-not $InstallDir) {
    if (Test-Path $existing) { $InstallDir = Split-Path $here -Parent }
    else { $InstallDir = Read-Answer 'Install into which folder' 'C:\Games\Tribal Rage Modern' }
}
$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)
$mod = Join-Path $InstallDir 'mod'
$stateFile = Join-Path $mod 'install.json'
$state = if (Test-Path $stateFile) { Get-Content -Raw $stateFile | ConvertFrom-Json }
$unfinished = Join-Path $mod 'copying'
if (-not $state -and -not (Test-Path $unfinished) -and (Test-Path $InstallDir) -and (Get-ChildItem -Force $InstallDir)) {
    throw "'$InstallDir' already has files in it and is not an install of this mod. Choose an empty or new folder."
}
if (-not $PSBoundParameters.ContainsKey('Cutscenes') -and -not $PSBoundParameters.ContainsKey('InstallDir')) {
    $Cutscenes = (Read-Answer 'Convert the cutscenes? This takes several minutes (y/n)' 'n') -like 'y*'
}

$original = Join-Path $mod 'TribalRage.original.exe'
$iso = if ($state) { [string]$state.iso } else { '' }
if (-not $state) {
    if (-not $Source) {
        $Source = Get-PSDrive -PSProvider FileSystem | Where-Object { Find-GameFolder $_.Root } |
            Select-Object -First 1 -ExpandProperty Root
        $Source = Read-Answer 'Your Tribal Rage 1.02 disc drive, folder, or .iso file (you can drag it here)' $Source
    }
    if (-not $Source -or -not (Test-Path -LiteralPath $Source)) { throw 'Could not find that disc, folder or file.' }
    $Source = (Resolve-Path -LiteralPath $Source).ProviderPath
    if ($Source -like '*.iso') {
        $iso = $Source
        $image = Get-DiskImage -ImagePath $iso
        if (-not $image.Attached) { $image = Mount-DiskImage -ImagePath $iso -PassThru }
        $Source = "$(($image | Get-Volume).DriveLetter):\"
    }
    $game = Find-GameFolder $Source
    if (-not $game) { throw "No Tribal Rage game files found in '$Source'." }
    $found = (Get-FileHash -LiteralPath (Join-Path $game 'TribalRage.exe') -Algorithm SHA256).Hash
    if ($found -ne $data.originalSha256) { throw 'This TribalRage.exe is not the unmodified version 1.02. Nothing was installed.' }

    'Copying the game (about 350 MB)...'
    New-Item -ItemType Directory -Force $InstallDir, $mod | Out-Null
    Set-Content $unfinished 'copy in progress'
    Copy-Item -Path (Join-Path $game '*') -Destination $InstallDir -Recurse -Force
    # files copied from a disc are read-only; the game and this installer need to write to them
    Get-ChildItem -LiteralPath $InstallDir -Recurse -File | Where-Object IsReadOnly | ForEach-Object { $_.IsReadOnly = $false }
    Copy-Item (Join-Path $InstallDir 'TribalRage.exe') $original
    Copy-Item -Path (Join-Path $here 'cnc-ddraw\*') -Destination $InstallDir -Recurse -Force
    Copy-Item (Join-Path $here 'cnc-ddraw-LICENSE.txt') $InstallDir
}

foreach ($name in 'install.ps1', 'play.ps1', 'colours.ps1', 'patches.json') {
    $from = Join-Path $here $name; $to = Join-Path $mod $name
    if ($from -ne $to) { Copy-Item $from $to -Force }
}
$run = '@powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0mod\{0}" %*'
Set-Content (Join-Path $InstallDir 'Play.cmd') -Encoding Ascii -Value @(($run -f 'play.ps1'), '@if errorlevel 1 pause')
Set-Content (Join-Path $InstallDir 'Fix Windows colours.cmd') -Encoding Ascii -Value ($run -f 'colours.ps1')

# Cutscenes: eight videos use the Indeo codec, which current Windows lacks.
$videos = @(Get-ChildItem -LiteralPath (Join-Path $InstallDir 'data') -Recurse -File -Filter *.avi |
    Where-Object { Test-Indeo $_.FullName })
$movies = $videos.Count -eq 0

# The game is complete and playable from here on, even if the conversion below is cancelled.
Write-Exe $original (Join-Path $InstallDir 'TribalRage.exe') $movies
Save-State $movies
Remove-Item $unfinished -ErrorAction SilentlyContinue

if ($Cutscenes -and -not $movies) {
    if (-not $Ffmpeg) {
        $local = Join-Path (Split-Path $here -Parent) 'ffmpeg.exe'
        $Ffmpeg = if (Test-Path $local) { $local } else { (Get-Command ffmpeg.exe -ErrorAction SilentlyContinue).Source }
    }
    if (-not $Ffmpeg -or -not (Test-Path -LiteralPath $Ffmpeg)) {
        throw 'ffmpeg.exe was not found (see README). The game is installed without cutscenes.'
    }
    $work = Join-Path $mod 'work'
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force $work | Out-Null
    try { Convert-Videos $videos $work }
    finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
    $movies = @($videos | Where-Object { Test-Indeo $_.FullName }).Count -eq 0
    Write-Exe $original (Join-Path $InstallDir 'TribalRage.exe') $movies
    Save-State $movies
}

if ($Shortcut) {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut(
        (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Tribal Rage Modern.lnk'))
    $link.TargetPath = Join-Path $InstallDir 'Play.cmd'
    $link.WorkingDirectory = $InstallDir
    $link.IconLocation = "$(Join-Path $InstallDir 'TribalRage.exe'),0"
    $link.WindowStyle = 7       # the launcher's console stays minimised
    $link.Save()
}

''
"Done. Cutscenes: $(if ($movies) { 'on' } else { 'off (run the installer on this folder again to add them)' })."
"Start the game with: $(Join-Path $InstallDir 'Play.cmd')"
