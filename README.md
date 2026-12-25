# Tribal Rage - Modern Systems Mod

Source for a fan mod for **Tribal Rage 1.02** (TalonSoft / Disintegrator, 1998). thx - machin.e

> For Sarah. My first ever mod is dedicated to her.

The mod fixes the original cutscenes, removes the grey borders around menu items, and rebalances
the game (tougher mines and buildings, a more aggressive computer player, a campaign money floor).
It also includes an installer that works on 64-bit Windows, where the disc's own 16-bit installer cannot run.

**Download the finished mod from ModDB:** _link here_

## What is (and is not) in this repository
- Only our own code: the patch tools, the installer and launcher scripts, and the build script.
- **No game files.** You need your own copy of Tribal Rage 1.02 (disc or image). The installer
  copies the game from your disc and applies the patch to your copy.
- The packaged mod ships byte changes only. The display wrapper
  [cnc-ddraw](https://github.com/FunkyFr3sh/cnc-ddraw) (MIT) is bundled in the ModDB download, not here.

## Layout
| Path | What |
|---|---|
| `tools/patch.py` | the reversible patches to `TribalRage.exe` |
| `tools/waves.py` | the optional attack-wave code (not part of the shipped build) |
| `tools/build_mod.py` | builds the download from the patches, installer and scripts |
| `mod/installer/Setup.cs` | the graphical installer (C#, built with the .NET Framework compiler) |
| `mod/src/` | scripts and readme that go into the download |
| `tools/trdis.py`, `tools/dta.py` | disassembly helper and the `.DTA` data reader used while researching |

Building needs Windows, Python 3 with `pillow` and `capstone`, a copy of the 1.02 game files extracted
to `extracted/`, and cnc-ddraw in `downloads/cnc-ddraw/`.

## Notes
Reverse engineering and patch code written with Claude, an AI assistant by Anthropic.
Unofficial fan project, not affiliated with or endorsed by the makers or current rights holders of Tribal Rage.
