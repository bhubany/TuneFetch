from __future__ import annotations

import argparse
import logging
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    import yt_dlp
except ImportError:
    print("yt-dlp is not installed. Install it with:\n    pip install yt-dlp")
    sys.exit(1)


# --------------------------------------------------------------------------- #
# Logging setup
# --------------------------------------------------------------------------- #

logger = logging.getLogger("tunefetch")


def setup_logging(verbose: bool = False) -> None:
    """Configure logging format and level."""
    level = logging.DEBUG if verbose else logging.INFO
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.propagate = False


# --------------------------------------------------------------------------- #
# Environment checks
# --------------------------------------------------------------------------- #


def find_ffmpeg() -> str | None:
    """Return the path to ffmpeg if it's available on PATH, else None."""
    return shutil.which("ffmpeg")


def ensure_ffmpeg_available() -> str:
    """Verify ffmpeg is installed. Exit with a clear message if not."""
    ffmpeg_path = find_ffmpeg()
    if ffmpeg_path is None:
        logger.error(
            "ffmpeg was not found on your PATH. MP3 conversion requires ffmpeg."
        )
        logger.error("Install it, then re-run this script:")
        logger.error("  Windows : winget install ffmpeg  (or choco install ffmpeg)")
        logger.error("  macOS   : brew install ffmpeg")
        logger.error("  Linux   : sudo apt install ffmpeg")
        sys.exit(1)
    logger.debug("Using ffmpeg at: %s", ffmpeg_path)
    return ffmpeg_path


# --------------------------------------------------------------------------- #
# URL handling
# --------------------------------------------------------------------------- #


def read_urls_from_file(filepath: str) -> list[str]:
    """Read newline-separated URLs from a text file, ignoring blanks/comments."""
    path = Path(filepath)
    if not path.exists():
        logger.error("File not found: %s", filepath)
        sys.exit(1)

    with path.open("r", encoding="utf-8") as f:
        urls = [
            line.strip()
            for line in f
            if line.strip() and not line.strip().startswith("#")
        ]
    return urls


# --------------------------------------------------------------------------- #
# Progress reporting
# --------------------------------------------------------------------------- #


class ProgressReporter:
    """Renders a single, in-place updating progress line per download."""

    def __init__(self) -> None:
        self._last_line_length: int = 0

    def _write(self, line: str) -> None:
        padded = line.ljust(self._last_line_length)
        print(f"\r{padded}", end="", flush=True)
        self._last_line_length = len(line)

    def hook(self, status: dict[str, Any]) -> None:
        state = status.get("status")

        if state == "downloading":
            filename = Path(status.get("filename", "")).name
            percent_str = status.get("_percent_str", "0%").strip()
            speed_str = status.get("_speed_str", "N/A").strip()
            eta_str = status.get("_eta_str", "N/A").strip()
            self._write(f"  {filename} | {percent_str} | {speed_str} | ETA {eta_str}")

        elif state == "finished":
            filename = Path(status.get("filename", "")).name
            self._write(f"  {filename} | 100% | converting to mp3...")
            print()  # move to next line once download phase is complete

        elif state == "error":
            print()
            logger.error("Download error for %s", status.get("filename", "unknown"))


# --------------------------------------------------------------------------- #
# Core download logic
# --------------------------------------------------------------------------- #


def build_ydl_opts(
    output_dir: str,
    quality: str,
    ffmpeg_path: str,
    reporter: ProgressReporter,
) -> dict[str, Any]:
    return {
        "format": "bestaudio/best",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": quality,
            },
            {"key": "FFmpegMetadata"},
        ],
        "ffmpeg_location": ffmpeg_path,
        "outtmpl": str(Path(output_dir) / "%(title)s.%(ext)s"),
        "noplaylist": False,
        "ignoreerrors": True,
        "progress_hooks": [reporter.hook],
        "quiet": True,  # suppress yt-dlp's own verbose console output
        "no_warnings": True,
        "noprogress": True,  # we render progress ourselves
        "restrictfilenames": False,
    }


def download(urls: list[str], output_dir: str, quality: str) -> None:
    ffmpeg_path = ensure_ffmpeg_available()

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    reporter = ProgressReporter()
    ydl_opts = build_ydl_opts(output_dir, quality, ffmpeg_path, reporter)

    succeeded = 0
    failed = 0

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        for url in urls:
            logger.info("Processing: %s", url)
            try:
                ydl.download([url])
                succeeded += 1
            except Exception as exc:
                failed += 1
                logger.error("Failed to download %s: %s", url, exc)

    logger.info("Done. Output directory: %s", out_path.resolve())
    logger.info("Summary: %d succeeded, %d failed", succeeded, failed)


# --------------------------------------------------------------------------- #
# CLI entry point
# --------------------------------------------------------------------------- #


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download high-quality MP3 audio from YouTube videos or playlists."
    )
    parser.add_argument(
        "urls", nargs="*", help="One or more YouTube video/playlist URLs"
    )
    parser.add_argument(
        "--file", "-f", help="Path to a text file containing URLs (one per line)"
    )
    parser.add_argument(
        "--output",
        "-o",
        default="./downloads",
        help="Output directory (default: ./downloads)",
    )
    parser.add_argument(
        "--quality",
        "-q",
        default="320",
        choices=["320", "256", "192", "128"],
        help="Audio bitrate in kbps (default: 320)",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable debug logging"
    )

    args = parser.parse_args()
    setup_logging(verbose=args.verbose)

    urls = list(args.urls)
    if args.file:
        urls.extend(read_urls_from_file(args.file))

    if not urls:
        parser.print_help()
        logger.error("No URLs provided. Pass URLs as arguments or use --file.")
        sys.exit(1)

    download(urls, args.output, args.quality)


if __name__ == "__main__":
    main()
