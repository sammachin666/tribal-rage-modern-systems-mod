# Tribal Rage recolours Windows itself (green text, dark buttons) while it runs, and leaves it that
# way if it is closed forcibly, crashes, or runs twice. This puts back your own saved colours.
#   colours.ps1                 restore now
#   colours.ps1 -WaitFor 1234   wait for that game process to end, then restore
param([int]$WaitFor)
if ($WaitFor) {
    Wait-Process -Id $WaitFor -ErrorAction SilentlyContinue
    if (Get-Process TribalRage -ErrorAction SilentlyContinue) { return }    # another copy is still running
}
# the eleven colours the game changes: Windows colour number = name under Control Panel\Colors
$changed = @{ 5 = 'Window'; 6 = 'WindowFrame'; 8 = 'WindowText'; 13 = 'Hilight'; 14 = 'HilightText'; 15 = 'ButtonFace'
    16 = 'ButtonShadow'; 17 = 'GrayText'; 18 = 'ButtonText'; 20 = 'ButtonHilight'; 22 = 'ButtonLight' }
$saved = Get-ItemProperty 'HKCU:\Control Panel\Colors'
$numbers = @(); $values = @()
foreach ($n in $changed.Keys) {
    $rgb = "$($saved.($changed[$n]))" -split ' '
    if ($rgb.Count -eq 3) { $numbers += $n; $values += [int]$rgb[0] + 256 * [int]$rgb[1] + 65536 * [int]$rgb[2] }
}
Add-Type -Namespace TribalRage -Name Colours -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetSysColors(int count, int[] numbers, int[] values);'
# changes the running session only; nothing is written to your settings
[void][TribalRage.Colours]::SetSysColors($numbers.Count, [int[]]$numbers, [int[]]$values)
