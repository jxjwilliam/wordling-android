#!/usr/bin/env python3
"""Regenerate Wordling's bundled English/Mandarin M4A clips on macOS."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


PROJECT_DIR = Path(__file__).resolve().parent
VOCABULARY = PROJECT_DIR / "app/src/main/assets/termvault.txt"
AUDIO_DIR = PROJECT_DIR / "app/src/main/assets/audio"


def read_entries(path: Path) -> list[tuple[str, str]]:
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "—" not in line:
            continue
        english, chinese = line.split("—", 1)
        english, chinese = english.strip(), chinese.strip()
        if english and chinese:
            # The slash is a visual separator in some translations, not spoken text.
            chinese = chinese.replace("/", "").replace("／", "")
            entries.append((english, chinese))
    return entries


def require_program(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required program not found: {name}")
    return path


def generate(entries: list[tuple[str, str]], say: str, ffmpeg: str,
             english_voice: str, chinese_voice: str) -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".wordling-audio-", dir=AUDIO_DIR.parent))
    try:
        for index, (english_text, chinese_text) in enumerate(entries):
            with tempfile.TemporaryDirectory(prefix="wordling-voice-") as temp:
                temp_dir = Path(temp)
                english_file = temp_dir / "english.aiff"
                chinese_file = temp_dir / "chinese.aiff"
                subprocess.run(
                    [say, "-v", english_voice, "-o", str(english_file), english_text],
                    check=True,
                )
                subprocess.run(
                    [say, "-v", chinese_voice, "-o", str(chinese_file), chinese_text],
                    check=True,
                )
                output_file = staging / f"w{index:03d}.m4a"
                subprocess.run(
                    [
                        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                        "-i", str(english_file),
                        "-f", "lavfi", "-t", "0.45", "-i", "anullsrc=r=24000:cl=mono",
                        "-i", str(chinese_file),
                        "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1[a]",
                        "-map", "[a]", "-c:a", "aac", "-b:a", "32k",
                        "-ar", "24000", "-ac", "1", str(output_file),
                    ],
                    check=True,
                )
            if (index + 1) % 25 == 0 or index + 1 == len(entries):
                print(f"Generated {index + 1}/{len(entries)}", flush=True)

        # Install the complete new set only after every clip was generated.
        for generated_file in staging.glob("w*.m4a"):
            os.replace(generated_file, AUDIO_DIR / generated_file.name)
        for existing_file in AUDIO_DIR.glob("w*.m4a"):
            try:
                index = int(existing_file.stem[1:])
            except ValueError:
                continue
            if index >= len(entries):
                existing_file.unlink()
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--english-voice", default="Samantha", help="macOS say voice for English")
    parser.add_argument("--chinese-voice", default="Tingting", help="macOS say voice for Mandarin")
    parser.add_argument(
        "--list-voices", action="store_true",
        help="show voices installed on this Mac and exit",
    )
    args = parser.parse_args()

    say = require_program("say")
    if args.list_voices:
        return subprocess.run([say, "-v", "?"], check=False).returncode

    ffmpeg = require_program("ffmpeg")
    if not VOCABULARY.is_file():
        print(f"Vocabulary file not found: {VOCABULARY}", file=sys.stderr)
        return 1
    entries = read_entries(VOCABULARY)
    if not entries:
        print(f"No valid English — Chinese entries found in {VOCABULARY}", file=sys.stderr)
        return 1

    print(f"Found {len(entries)} entries in {VOCABULARY}")
    print(f"Output: {AUDIO_DIR} (w000.m4a, w001.m4a, …)")
    try:
        generate(entries, say, ffmpeg, args.english_voice, args.chinese_voice)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        print(f"Audio generation failed: {error}", file=sys.stderr)
        return 1
    print(f"Done: generated {len(entries)} M4A clips.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
