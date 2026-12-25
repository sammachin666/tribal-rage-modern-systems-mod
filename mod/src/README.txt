TRIBAL RAGE - MODERN SYSTEMS MOD  (0.1 beta)
thx - machin.e
============================================

For Sarah. My first ever mod is dedicated to her.

This mod fixes the original cutscenes and removes the grey borders around menu items.
It also rebalances the 1998 strategy game Tribal Rage for current Windows.
This download contains NO game files. You need your own copy of Tribal Rage version 1.02
(disc or disc image).


YOU NEED
  - Tribal Rage 1.02: the disc, or an .iso of it.
  - Windows 10 or 11. Tested only on one Windows 11 PC so far.
  - DirectPlay. If Windows offers to install it when the game first starts, accept.
    Otherwise: Control Panel > Programs > Turn Windows features on or off >
    Legacy Components > DirectPlay.
  - For cutscenes (optional): ffmpeg, a free tool, from https://ffmpeg.org/download.html
    (or in a terminal:  winget install Gyan.FFmpeg ). Either have it installed, or put
    ffmpeg.exe next to TribalRageModSetup.exe.
  - About 450 MB of free space.


INSTALL
  1. Unzip this download somewhere.
  2. Double-click TribalRageModSetup.exe. Windows may warn that it is from an unknown
     publisher (it is not code-signed): More info > Run anyway.
     Install.cmd does the same job in a text window if you prefer.
  3. Show it your disc drive or .iso and choose a folder. Tick "Convert the cutscenes"
     if you want them.
  4. Press Play, or use the desktop shortcut / Play.cmd in the install folder. Keep the
     disc in, or let the launcher mount your .iso.

To add the cutscenes later: run the installer again, choose the same folder, tick the
box and press APPLY. Your saved games are kept.

The installer only writes to the folder you choose. Play.cmd also updates the game's
settings file (TribalRage.ini under %LOCALAPPDATA%\VirtualStore\Windows); if you already
had one, the first version is kept beside it as TribalRage.ini.before-mod.

Uninstall: delete the install folder.


WHAT CHANGES

  - Runs full screen at 640x480 through the cnc-ddraw wrapper.
  - Opening cutscenes play again (optional, converted on your PC).
  - The grey boxes around menu panels are gone.
  - Nanotech mines keep working when damaged, and no longer damage themselves.
  - Other buildings keep working until their health drops below a quarter (was half).
    Both of these apply to the enemy too.
  - The computer attacks more readily, and can choose targets it cannot see.
  - The computer goes after mines half as often.
  - You start campaign battles with at least 10,000 credits.


KNOWN ISSUES AND LIMITS (beta)
  - While running, the original game turns some Windows colours green. The launcher puts
    your colours back when the game ends. If any stay green, run "Fix Windows colours.cmd"
    in the install folder (signing out of Windows also fixes it).
  - Multiplayer is untested. All players would likely need this same mod.
  - The campaign map once showed striped graphics after buying technology.
  - One unit was once seen moving far too fast.
  - The cutscene fix has had little testing; one earlier attempt stuttered and closed
    the game. If that happens, install to a new folder with the box unticked.
  - On PCs with more than one display, a minimised game may return on the wrong screen.
    Press Alt+Enter, move the window back, and press Alt+Enter again.


CREDITS
  thx - machin.e
  Reverse engineering and patch code written with Claude, an AI assistant by Anthropic.
  cnc-ddraw by FunkyFr3sh (MIT licence, see files\cnc-ddraw-LICENSE.txt).

This is an unofficial fan project, not affiliated with or endorsed by the makers or
current rights holders of Tribal Rage. Use at your own risk.
