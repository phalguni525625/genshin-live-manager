"""Create the 'Genshin Live' desktop shortcut (Windows)."""
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
START_BAT = BASE / "scripts" / "start.bat"


def create_shortcut() -> str:
    desktop = Path(os.path.expanduser("~")) / "Desktop"
    desktop.mkdir(parents=True, exist_ok=True)
    lnk_path = desktop / "Genshin Live.lnk"

    try:
        import win32com.client  # pywin32
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(str(lnk_path))
        shortcut.Targetpath = str(START_BAT)
        shortcut.WorkingDirectory = str(BASE)
        shortcut.WindowStyle = 1
        shortcut.Description = "Launch Genshin Live Manager"
        shortcut.save()
        return str(lnk_path)
    except ImportError:
        pass

    # Fallback: write a .bat launcher on the desktop (no pywin32 needed)
    bat = desktop / "Genshin Live.bat"
    bat.write_text(
        f'@echo off\r\nstart "" "{START_BAT}"\r\n',
        encoding="utf-8",
    )
    return str(bat)


if __name__ == "__main__":
    p = create_shortcut()
    print(f"Shortcut created: {p}")