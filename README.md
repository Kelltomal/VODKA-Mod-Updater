# VODKA Mod Updater

Unofficial Windows x64 companion for [VODKA](https://github.com/skuza-oss/vodka). This is a standalone prototype for [issue #4740](https://github.com/skuza-oss/vodka/issues/4740). It checks installed mods before starting the launcher. The window and reports are in Russian.

## Run

Download the Windows ZIP from [Releases](https://github.com/Kelltomal/VODKA-Mod-Updater/releases/latest), extract it to a separate folder, and start **Scan.cmd** for a first look. Select the folder containing **vodka-launcher.exe**. No Python installation is needed for the release build.

| Entry point | Behavior |
| --- | --- |
| Scan.cmd | Check versions and show results without updating mods or launching VODKA. Close the window when done. |
| VODKA-Mod-Updater.exe | Check versions and open VODKA. Remembers your chosen folder. |
| AutoUpdate.cmd | Opt in to applying supported updates, then launch VODKA. Close the game first. |
| ChooseFolder.cmd | Choose a different VODKA folder and run a normal check. |

Only use a trusted installation. The build is unsigned. No game, mods or launcher binaries are bundled. To stop using the updater, launch VODKA directly.

## How detection works

The local baseline contains SHA-256 fingerprints and relative paths derived from ten public releases. A first match requires all tracked files for a package. Only a baseline match or a previous verified installation managed by this app can enter the update path. Missing versions and customized installations can show **Нет совпадения**. This does not mean a mod is absent. A local change to a tracked file blocks replacement.

The [PortWatch feed](https://portwatch-vi.xyz/data/mods.json) is cached for six hours. Known packages are matched by repository. Additional files are checked for unique names and embedded repository URLs. These hints appear in **Файлы модов** and cannot trigger installation. No local file contents are sent to PortWatch. GitHub remains the source of release downloads. Editing associations in the UI is a proposed feature.

| Project | Baseline |
| --- | --- |
| [VISE](https://github.com/letilav0/VISE) | 0.9.1 |
| [Real Garages VI](https://github.com/korpsicle/real-garages-vi) | 0.10.2 |
| [Enhanced Triggers](https://github.com/kGierek/enhanced-triggers) | 0.1.86 |
| [HUD Meters](https://github.com/bwcon/vice-hud-meters) | 1.1.3 |
| [Phone Kit](https://github.com/dazacode/phone-kit) | 0.3.0 |
| [NativeQuit](https://github.com/0xAuro/NativeQuit) | 0.2.2 |
| [TrueKeys](https://github.com/FiveNine/truekeys) | 0.6.2 |
| [Achievements](https://github.com/Sumo1433/SumoNoir-Achievements) | 3.2.0 |
| [Dispatch Life](https://github.com/HUKZSH/Dispatch-Life) | 4.3.0 |
| [DualSense Audio](https://github.com/Gooreek/VI-DualSense-Audio) | 0.6.4 |

The VISE profile targets game build 1.0.2.1 with five active Luau examples, including Alt+Y for the Leonida tour and Alt+D for the speed tracker. Standard VISE installations without those scripts will not match this specific profile.

## Limits and recovery

GitHub checks rely on release page formats, asset names and published SHA-256 digests. Updates require the expected ZIP layout. Verification of the download does not establish runtime compatibility. Back up your installation before opting in. Auto mode can replace executable plugins. Updates cover mapped files only and do not remove obsolete files. This prototype has no universal dependency resolver.

State is stored under %LOCALAPPDATA%\Kelltomal\VODKA-Mod-Updater in a per-installation directory. See history.log, detected.txt and backups. Each backup contains previous versions of changed files and a list of paths. The updater attempts recovery after a failed write and checks for interrupted transactions on the next normal start.

## Build from source

Use 64-bit Python 3.13 on Windows with Tk support. In the source folder run the following in Command Prompt.

```bat
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
build.cmd
```

The executable is produced in dist. Run from source with `python updater.py --scan`. To produce a local detection report without opening the game, run `python updater.py --scan --report "D:\Games\VODKA"` with your actual path.

The implementation was prepared with OpenAI Codex. The banner is AI-generated. This project is independent of the VODKA and PortWatch maintainers.
