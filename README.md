# FlashCap

A minimal Windows screenshot tool. It runs in the background, sits in the system tray, and copies each capture to the clipboard while also saving it as a PNG.

## Features

- **Region capture.** Draw a rectangle on screen and capture that area. Multiple monitors are supported.
- **Fullscreen.** Capture the entire virtual desktop in one image.
- **Automatic save.** Every capture is copied to the clipboard and written to the save folder as `FlashCap_YYYYMMDD_HHMMSS.png`. The default folder is `Pictures\FlashCap`.
- **Save as.** The Save button on the panel writes the last image to a location you choose, as a PNG.
- **System tray.** Open the panel, region capture, fullscreen, settings, or quit from the tray menu.
- **Hotkeys.** Global shortcuts for the panel, region capture, and fullscreen. They can be changed in Settings.
- **Start with Windows.** Optional. On startup the app stays in the tray and does not open the panel by itself.
- **Single instance.** A second copy will not start if FlashCap is already running.

## Hotkeys

| Action | Default |
| --- | --- |
| Open the panel | `Ctrl+Shift+S` |
| Select a region | `Ctrl+Shift+R` |
| Fullscreen | `Ctrl+Alt+S` |

Hotkeys use the form `ctrl+shift+s`. Modifiers: `ctrl`, `alt`, `shift`, `win`. The key is a letter or `f1`–`f12`. The three shortcuts must be different from each other.

Press `Esc` to cancel a region selection.

## Usage

1. Start FlashCap. It appears in the notification area.
2. Click the tray icon, or press `Ctrl+Shift+S`, to open the panel. The panel can be dragged.
3. Use **Region** or **Fullscreen** to take a capture.
4. The image is copied to the clipboard and saved to the save folder. A short notification shows the file name.

Panel buttons: Region, Fullscreen, Save, Settings, Quit.

In Settings you can change the save folder, start-with-Windows, and the hotkeys. Pass `--tray-only` to start in the tray without opening the panel. The installer’s “start with Windows” option uses this mode.

## Requirements

- Windows (x64)
- Python 3.11 or newer (to run from source)
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/), `keyboard`, and Pillow

## Run from source

```powershell
py -m pip install -r requirements.txt
py main.py
```

Use `pythonw main.py` to run without a console window.

## Build

PyInstaller produces `dist\FlashCap\FlashCap.exe`. If Inno Setup 6 is installed, the script also builds the installer `dist\FlashCapSetup-1.0.0.exe`.

```powershell
.\scripts\build.ps1
```

Skip the installer:

```powershell
.\scripts\build.ps1 -SkipInstaller
```

If Inno Setup is missing, the script still leaves the runnable app in place. Installer tool: [Inno Setup 6](https://jrsoftware.org/isdl.php).

The build dependency is listed in `requirements-build.txt` (`pyinstaller`).

## Project layout

```
main.py                  Entry point and single-instance lock
flashcap/app/            Tray, hotkeys, and UI wiring
flashcap/core/           Capture, settings, hotkeys, Windows startup
flashcap/ui/             Panel, region overlay, settings, toast
flashcap/resources/      Stylesheet
installer/               Inno Setup script
scripts/build.ps1        Packaging script
FlashCap.spec            PyInstaller configuration
```

## License

This repository does not include a license file. Check with the project owner before using it.
