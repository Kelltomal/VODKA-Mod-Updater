[![Читать на русском](https://raw.githubusercontent.com/Kelltomal/VODKA-Mod-Updater/main/read-ru.svg)](https://github.com/Kelltomal/VODKA-Mod-Updater/blob/main/README.ru.md)

## Switch to Russian

Open **Mod files → Language • config.ini**, or press **Win + R** and enter `%LOCALAPPDATA%\Kelltomal\VODKA-Mod-Updater\config.ini`. Setup or the first run creates this file. Under `[interface]`, change the existing language line and save the file.

```ini
[interface]
language = ru
```

Restart the updater. Use `language = en` for English, the default. The setting is shared by installed and portable copies under your Windows account. Reinstalling keeps your choice.

## Install on Windows x64

### 1. Install the updater

Close VODKA and the game. Download **VODKA-Mod-Updater-Setup.exe** from **Assets** below. It includes the updater and needs no Python installation or administrator rights. The Windows build is unsigned.

Run Setup. Check the folder it found or click **Browse** and select **vodka-launcher.exe**. Leave the checkbox selected for automatic updates, or clear it to check versions only. Click **Install**. Setup saves a copy of your existing VODKA desktop shortcut.

![Setup with the VODKA folder, automatic updates checkbox and Install button](https://raw.githubusercontent.com/Kelltomal/VODKA-Mod-Updater/main/setup-en.png)

### 2. Create the shortcut manually only if you chose the portable ZIP

**Skip this step if you used Setup.** Extract **VODKA-Mod-Updater-portable-win-x64.zip** to a permanent folder. Run **CreateShortcut.cmd**, verify the VODKA folder and click **Create shortcut**. Keep the extracted folder in place. Run the same command again to change the folder or update mode.

![Portable shortcut tool showing Create shortcut](https://raw.githubusercontent.com/Kelltomal/VODKA-Mod-Updater/main/shortcut-en.png)

### 3. Check your mods and launch VODKA

Open **VODKA** on the desktop. The updater checks installed packages and then opens the launcher. Start the game as usual. For a check without starting VODKA, run **Scan.cmd** from the updater folder.

![Example of the mod check with versions, sources and status for ten packages](https://raw.githubusercontent.com/Kelltomal/VODKA-Mod-Updater/main/mod-check-en.png)

The screenshots use an example folder and sample mod profiles. Results depend on your installation. Back up your mods before enabling automatic updates.

### 4. Review missing or modified files

Select **Mod files**. If the updater finds a mismatch, it pauses and shows which files differ. Select a package and then the affected files. Use **Repair selected** and confirm to restore those files from the verified release. Modified files are backed up first. Use **Exclude / include** for intentional changes or missing optional scripts. For an unknown version, compare it manually with the official release. The updater will not guess which files to replace.

![File review showing a missing script and a modified script with Repair selected](https://raw.githubusercontent.com/Kelltomal/VODKA-Mod-Updater/main/repair-en.png)

### 5. Keep a local project or switch to GitHub

In **Mod files**, select a package or an additional file and click **Local development**. The updater remembers this choice for the installation and skips its updates. Select **GitHub updates** to resume checks. Built-in packages return to their original repository. For your own file, enter or change the public GitHub repository URL and click **Check release**.

![A local script selected with GitHub updates available](https://raw.githubusercontent.com/Kelltomal/VODKA-Mod-Updater/main/local-en.png)

For a custom file the latest release needs a matching filename or one ZIP containing exactly one file of that name. A published SHA-256 digest is required. Review the repository and release before confirming any replacement. A different file is not necessarily newer. Custom files are never silently replaced. Use **Done** to return to the main window.

## Upgrade or uninstall

Close the updater and rerun Setup to upgrade or change settings. To uninstall, open **Windows Settings → Apps → Installed apps → VODKA Mod Updater**. If the shortcut still targets the installed updater, the uninstaller restores your previous shortcut when a backup exists. For portable installations, remove the shortcut manually. Your mods and settings remain in place.

The original shortcut backup is stored at `%LOCALAPPDATA%\Kelltomal\VODKA-Mod-Updater\Original-VODKA.lnk`.
