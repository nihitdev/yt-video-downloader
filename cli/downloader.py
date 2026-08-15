#!/usr/bin/env python3
"""Small interactive video/audio downloader powered by yt-dlp."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

try:
    import yt_dlp
except ImportError:
    print("Missing dependency: yt-dlp\nRun: ./setup.sh", file=sys.stderr)
    raise SystemExit(1)


def validate_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"unsupported URL (expected HTTP or HTTPS): {value}")
    return value


def progress_hook(status: dict) -> None:
    if status.get("status") == "finished":
        print("\nDownload finished; processing file...")


def download(
    url: str,
    output_dir: Path,
    audio_only: bool,
    quality: str,
    hook: Callable[[dict], None] | None = None,
    logger: object | None = None,
) -> None:
    validate_url(url)
    output_dir.mkdir(parents=True, exist_ok=True)
    options: dict = {
        "outtmpl": str(output_dir / "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": False,
        "restrictfilenames": True,
        "progress_hooks": [hook or progress_hook],
        "ignoreerrors": False,
    }
    if logger is not None:
        options["logger"] = logger

    if audio_only:
        options.update(
            {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
        )
    elif quality == "best":
        options.update(
            {
                "format": "bestvideo+bestaudio/best",
                "merge_output_format": "mp4",
            }
        )
    else:
        height = int(quality)
        options.update(
            {
                "format": (
                    f"bestvideo[height<={height}]+bestaudio/"
                    f"best[height<={height}]/best"
                ),
                "merge_output_format": "mp4",
            }
        )

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download videos, playlists, or MP3 audio using yt-dlp."
    )
    parser.add_argument("urls", nargs="*", help="One or more video or playlist URLs")
    parser.add_argument(
        "-f", "--file", type=Path, help="Text file containing one URL per line"
    )
    parser.add_argument("-a", "--audio", action="store_true", help="Save as 192k MP3")
    parser.add_argument(
        "-q",
        "--quality",
        choices=("best", "360", "480", "720", "1080", "1440", "2160"),
        default="best",
        help="Maximum video height (default: best available)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path.home() / "Downloads" / "YouTube",
        help="Download directory (default: ~/Downloads/YouTube)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    urls = list(args.urls)
    if args.file:
        try:
            urls.extend(
                line.strip()
                for line in args.file.expanduser().read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            )
        except OSError as error:
            print(f"Could not read URL file: {error}", file=sys.stderr)
            return 2
    if not urls:
        try:
            entered = input("Paste URL(s), separated by spaces: ").strip()
        except EOFError:
            entered = ""
        urls = entered.split()
    if not urls:
        print("No URLs provided.", file=sys.stderr)
        return 2

    invalid = []
    for url in urls:
        try:
            validate_url(url)
        except ValueError as error:
            invalid.append(str(error))
    if invalid:
        for error in invalid:
            print(error, file=sys.stderr)
        return 2

    output_dir = args.output.expanduser()
    failed = 0
    try:
        for number, url in enumerate(urls, 1):
            print(f"\n[{number}/{len(urls)}] Downloading: {url}")
            try:
                download(url, output_dir, args.audio, args.quality)
            except (yt_dlp.utils.DownloadError, OSError, ValueError) as error:
                failed += 1
                print(f"Download failed: {error}", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130

    print(f"\nFinished: {len(urls) - failed} succeeded, {failed} failed")
    print(f"Saved in: {output_dir.resolve()}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
