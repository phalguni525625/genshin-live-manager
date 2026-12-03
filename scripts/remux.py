"""Remux a completed MKV recording to MP4 with FFmpeg (no re-encode).

Usage: python scripts\remux.py <input.mkv>
Produces <input>.mp4 alongside the source. Never deletes the source.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from app.core.diagnostics import ffmpeg_path


def remux(src: Path) -> Path:
    if src.suffix.lower() != ".mkv":
        raise SystemExit("Only .mkv input is supported for remux.")
    if not src.exists():
        raise SystemExit(f"Input not found: {src}")
    ff = ffmpeg_path()
    if not ff:
        raise SystemExit("ffmpeg not found.")
    dst = src.with_suffix(".mp4")
    if dst.exists():
        raise SystemExit(f"Refusing to overwrite existing {dst}")
    cmd = [ff, "-y", "-i", str(src), "-c", "copy", str(dst)]
    subprocess.run(cmd, check=True)
    return dst


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts\\remux.py <input.mkv>")
    out = remux(Path(sys.argv[1]))
    print(f"Remuxed to {out}")